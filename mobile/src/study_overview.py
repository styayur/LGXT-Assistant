"""Task-first overview derived only from server fields, including partial failures."""
from datetime import datetime


def deadline_key(value):
    if not isinstance(value, str) or not value.strip():
        return (1, float('inf'))
    try:
        return (0, datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp())
    except (ValueError, OverflowError):
        return (1, float('inf'))


def _failure(course, message, kind='unknown'):
    text = message if isinstance(message, str) and message else '课程作业加载失败'
    return {
        'courseId': course.get('courseId'),
        'courseName': course.get('courseName') or '',
        'message': text,
        'kind': kind if isinstance(kind, str) and kind else 'unknown',
    }


def _kind(loaded):
    kind = getattr(loaded, 'kind', None)
    return kind if isinstance(kind, str) and kind else 'unknown'


def overview(courses, load_works):
    pending, done, total, failed = [], 0, 0, 0
    failures, works_by_course = [], {}
    for course in courses:
        course_id = course.get('courseId')
        try:
            loaded = load_works(course_id)
        except Exception:
            failed += 1
            failures.append(_failure(course, '课程作业加载失败', 'exception'))
            continue
        ok = bool(loaded[0]) if isinstance(loaded, tuple) and loaded else False
        works = loaded[1] if isinstance(loaded, tuple) and len(loaded) > 1 else None
        if not ok or not isinstance(works, list):
            failed += 1
            failures.append(_failure(course, works, _kind(loaded)))
            continue
        works_by_course[course_id] = works
        for work in works:
            total += 1
            if work.get('grade') is not None:
                done += 1
            else:
                pending.append((course, work))
    pending.sort(key=lambda item: deadline_key(item[1].get('expireTime')))
    return {
        'pending': pending,
        'done': done,
        'total': total,
        'failed': failed,
        'failures': failures,
        'works_by_course': works_by_course,
        'loaded_courses': len(works_by_course),
        'coverage_complete': failed == 0,
    }
