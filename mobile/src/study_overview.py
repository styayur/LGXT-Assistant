"""Task-first overview derived only from server fields, including partial failures.

Course access, assignment loading and the dashboard scope stay separate concerns:
an unactivated course is a business state, not a transport failure.
"""
if __package__:
    from .deadlines import parse
else:
    from deadlines import parse

ACCESS_ACTIVE = 'active'
ACCESS_INACTIVE = 'inactive'
ACCESS_RESTRICTED = 'restricted'
ACCESS_UNKNOWN = 'unknown'

# Structured platform codes that mean "this account has not activated the course".
# Verified against docs/evidence/android-3.3.1/public-login-contract.json: only 0
# (success) and -1 (expired session) are established, so text markers below carry the
# identification until a code is confirmed on the real platform.
INACTIVE_CODES = frozenset()
INACTIVE_MARKERS = ('增值码', '还没绑定', '未绑定', '尚未绑定', '未激活', '尚未激活', '未开通')


def deadline_key(value):
    when = parse(value)
    if when:
        return (0, when.timestamp())
    # A day alone is sortable among imprecise dates but cannot establish urgency.
    from datetime import date
    try:
        return (1, date.fromisoformat(value).toordinal())
    except (ValueError, TypeError):
        return (2, 0)


def course_id(course):
    value = course.get('courseId')
    return '' if value is None else str(value)


def _course(course, message=''):
    entry = {'courseId': course.get('courseId'), 'courseName': course.get('courseName') or ''}
    if message:
        entry['message'] = message
    return entry


def _failure(course, message, kind='unknown', retryable=True):
    text = message if isinstance(message, str) and message else '课程作业加载失败'
    return _course(course, text) | {
        'kind': kind if isinstance(kind, str) and kind else 'unknown',
        'retryable': bool(retryable),
    }


def _kind(loaded):
    kind = getattr(loaded, 'kind', None)
    return kind if isinstance(kind, str) and kind else 'unknown'


def classify_access(loaded):
    """Map one myCourseWorks result to a course access state without guessing."""
    if not isinstance(loaded, tuple) or not loaded:
        return ACCESS_UNKNOWN
    marker = getattr(loaded, 'kind', None)
    if marker in (ACCESS_ACTIVE, ACCESS_INACTIVE, ACCESS_RESTRICTED):
        return marker
    if loaded[0]:
        works = loaded[1] if len(loaded) > 1 else None
        return ACCESS_ACTIVE if isinstance(works, list) else ACCESS_UNKNOWN
    if marker == 'access':
        return ACCESS_RESTRICTED
    if marker != 'client':
        return ACCESS_UNKNOWN
    code = getattr(loaded, 'code', None)
    if code is not None and str(code) in INACTIVE_CODES:
        return ACCESS_INACTIVE
    message = loaded[1] if len(loaded) > 1 and isinstance(loaded[1], str) else ''
    if any(marker in message for marker in INACTIVE_MARKERS):
        return ACCESS_INACTIVE
    return ACCESS_UNKNOWN


def overview(courses, load_works, wanted_ids=None):
    """Aggregate only the courses in the dashboard scope, from one source of truth.

    ``wanted_ids`` of ``None`` is automatic mode: every course is probed and the
    access classification alone decides what stays out of the statistics.
    """
    pending, done, total, failed = [], 0, 0, 0
    failures, works_by_course, access = [], {}, {}
    inactive, scoped = [], []
    wanted = None if wanted_ids is None else {str(value) for value in wanted_ids}
    for course in courses:
        key = course_id(course)
        if wanted is not None and key not in wanted:
            continue
        scoped.append(_course(course))
        try:
            loaded = load_works(course.get('courseId'))
        except Exception:
            failed += 1
            access[key] = ACCESS_UNKNOWN
            failures.append(_failure(course, '课程作业加载失败', 'exception'))
            continue
        state = classify_access(loaded)
        access[key] = state
        message = loaded[1] if len(loaded) > 1 and isinstance(loaded[1], str) else ''
        if state == ACCESS_ACTIVE:
            works = loaded[1]
            works_by_course[course.get('courseId')] = works
            for work in works:
                total += 1
                if work.get('grade') is not None:
                    done += 1
                else:
                    pending.append((course, work))
        elif state == ACCESS_INACTIVE:
            inactive.append(_course(course, message))
        else:
            failed += 1
            failures.append(_failure(course, message, _kind(loaded),
                                     retryable=bool(getattr(loaded, 'retryable', True))))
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
        'access': access,
        'inactive': inactive,
        'inactive_count': len(inactive),
        'scope_courses': scoped,
        'scope_count': len(scoped),
        'selected_count': len(works_by_course),
        'course_total': len(courses),
        'excluded_count': len(courses) - len(scoped),
        'automatic': wanted is None,
    }
