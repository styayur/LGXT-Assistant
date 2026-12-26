"""College platform wall times use UTC+08. Never turn date-only values into midnight."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re

CAMPUS = timezone(timedelta(hours=8))
STAMP = '%Y%m%dT%H%M%SZ'


def parse(value):
    if not isinstance(value, str) or not re.fullmatch(
            r'\d{4}-\d\d-\d\d[ T]\d\d:\d\d(?::\d\d(?:\.\d{1,6})?)?(?:Z|[+-](?:0\d|1[0-4]):[0-5]\d)?', value.strip()):
        return None
    try:
        when = datetime.fromisoformat(value.strip())
        if when.tzinfo is None:
            when = when.replace(tzinfo=CAMPUS)
        if abs(when.utcoffset()) > timedelta(hours=14):
            return None
        local = when.astimezone(CAMPUS)
        if 1970 <= local.year <= 9998:
            return local
    except (ValueError, OverflowError):
        return None


def describe(value, now=None):
    when = parse(value)
    if not when:
        return '截止时间未知', '请向平台核对'
    now = (now or datetime.now(CAMPUS)).astimezone(CAMPUS)
    seconds = (when - now).total_seconds()
    days = (when.date() - now.date()).days
    group = ('已逾期' if seconds < 0 else '今日截止' if not days else
             '即将截止' if days <= 3 else '未来作业')
    minutes = abs(int(seconds / 60))
    distance = (f'{minutes // 1440} 天' if minutes >= 1440 else
                f'{minutes // 60} 小时 {minutes % 60} 分' if minutes >= 60 else
                f'{minutes} 分' if minutes else '不足 1 分')
    return group, ('已过 ' if seconds < 0 else '还剩 ') + distance


def escape(value):
    value = re.sub(r'[\x00-\x09\x0b\x0c\x0e-\x1f\x7f]', ' ', str(value))
    return re.sub(r'\r\n?|\n', r'\\n', value.replace('\\', '\\\\').replace(',', '\\,').replace(';', '\\;'))


def fold(line):
    current = bytearray()
    for char in line:
        encoded = char.encode()
        if len(current) + len(encoded) > 75:
            yield bytes(current)
            current = bytearray(b' ')
        current.extend(encoded)
    yield bytes(current)


def calendar(pairs, owner, now=None):
    """RFC 5545 instantaneous VEVENTs. Return skipped count for the picker UI."""
    stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime(STAMP)
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//LGXT Assistant//Continuity//ZH']
    seen, skipped = set(), 0
    for course, work in pairs:
        when = parse(work.get('expireTime'))
        ids = (course.get('courseId'), work.get('workId'))
        if not when or any(type(i) not in (int, str) or not str(i).strip() for i in ids):
            skipped += 1
            continue
        uid = hashlib.sha256(json.dumps([owner, *map(str, ids)]).encode()).hexdigest()
        if uid in seen:
            continue
        seen.add(uid)
        lines.extend(['BEGIN:VEVENT', f'UID:{uid}@lgxt-assistant.local', 'DTSTAMP:' + stamp,
                      'DTSTART:' + when.astimezone(timezone.utc).strftime(STAMP),
                      'SUMMARY:' + escape(work.get('workName') or '作业截止'),
                      'DESCRIPTION:' + escape('作业截止 · ' + str(course.get('courseName') or '课程')),
                      'END:VEVENT'])
    if not seen:
        raise ValueError('没有截止时间和编号明确的待办作业')
    lines.append('END:VCALENDAR')
    return b'\r\n'.join(part for line in lines for part in fold(line)) + b'\r\n', skipped
