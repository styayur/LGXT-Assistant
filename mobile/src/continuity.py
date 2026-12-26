"""Account-scoped snapshot projection. A disk result can never certify completion."""
import hashlib
import json
import time
from datetime import datetime

if __package__:
    from . import dashboard_scope
    from .study_overview import overview, ACCESS_INACTIVE, ACCESS_UNKNOWN
    from .lgxt_transport import Outcome
    from .deadlines import CAMPUS
else:
    import dashboard_scope
    from study_overview import overview, ACCESS_INACTIVE, ACCESS_UNKNOWN
    from lgxt_transport import Outcome
    from deadlines import CAMPUS


def namespace(origin, username):
    return hashlib.sha256(json.dumps([origin.rstrip('/'), username.strip()]).encode()).hexdigest()


def valid_list(items, field):
    if not isinstance(items, list):
        return False
    seen = set()
    for item in items:
        if not isinstance(item, dict) or type(item.get(field)) not in (str, int):
            return False
        key = str(item[field])
        if not key.strip() or len(key) > 200 or key in seen:
            return False
        seen.add(key)
    return True


def project(work):
    # Save completion only, never the score, answers, image URLs or response envelope.
    out = {'workId': work['workId'], 'grade': 1 if work.get('grade') is not None else None}
    for key in ('workName', 'expireTime', 'tryTimes', 'times'):
        if type(work.get(key)) in (str, int) and len(str(work[key])) <= 1024:
            out[key] = work[key]
    return out


def snapshot(courses, result, previous=None, now=None):
    old = previous or {}
    stamp = int(time.time() if now is None else now)
    data = {'version': 1, 'checked': stamp, 'complete': old.get('complete'), 'rows': {}}
    if not result['failed'] and (result['scope_count'] or not courses):
        data['complete'] = stamp
    for course in courses:
        cid = course['courseId']
        key = str(cid)
        access = result['access'].get(key)
        row = {'courseId': cid, 'courseName': str(course.get('courseName') or '')[:1024],
               'access': access, 'at': stamp}
        if cid in result['works_by_course']:
            row['works'] = [project(work) for work in result['works_by_course'][cid]]
        elif access in (None, ACCESS_UNKNOWN):
            prior = old.get('rows', {}).get(key, {})
            if 'works' in prior:
                row.update(works=prior['works'], at=prior['at'])
        data['rows'][key] = row
    if len(json.dumps(data).encode()) > 4 * 1024 * 1024:
        raise ValueError('Snapshot too large')
    return data


def restore(data, scope):
    if not isinstance(data, dict) or data.get('version') != 1:
        return None
    try:
        rows = data['rows']
        if not isinstance(rows, dict) or not 0 < data['checked'] <= time.time() + 60:
            return None
        courses = []
        for key, row in rows.items():
            if (key != str(row['courseId']) or not isinstance(row['courseName'], str)
                    or not 0 < row['at'] <= data['checked']
                    or not valid_list(row.get('works', []), 'workId')):
                return None
            courses.append({'courseId': row['courseId'], 'courseName': row['courseName']})
        if not valid_list(courses, 'courseId'):
            return None

        def load(cid):
            row = rows[str(cid)]
            if row['access'] == ACCESS_INACTIVE:
                return Outcome(False, '未激活', kind=ACCESS_INACTIVE)
            if 'works' in row:
                return True, [project(w) for w in row['works']]
            return Outcome(False, '未缓存，联网后刷新', kind='unknown', retryable=False)

        result = overview(courses, load, dashboard_scope.wanted_ids(scope, courses))
        result['cached'] = True
        return courses, result
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return None


def label(data, cached, partial):
    status = '历史缓存 · 当前状态未验证' if cached else '部分同步' if partial else '平台数据'
    stamp = data.get('complete') if data else None
    if type(stamp) is int and 0 < stamp <= time.time() + 60:
        text = datetime.fromtimestamp(stamp, CAMPUS).strftime('%m-%d %H:%M')
        return status + (' · 已过期' if time.time() - stamp >= 86400 else '') + ' · 上次完整同步 ' + text
    return status + ' · 尚无完整同步'
