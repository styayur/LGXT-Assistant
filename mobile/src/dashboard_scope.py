"""Per-account dashboard statistics scope, kept in the existing local notes store.

Access state (is the course activated) and user choice (which courses the home page
counts) are independent: excluding a course never claims it is inactive.
"""
import hashlib

MODE_AUTO = 'auto'
MODE_MANUAL = 'manual'
SCHEMA_VERSION = 1
KEY_PREFIX = 'lgxt.dashboard-scope.v1.'
MAX_SELECTED = 400
MAX_ID_LENGTH = 64


def scope_key(username):
    account = (username or '').strip()
    digest = hashlib.sha256(account.encode('utf-8')).hexdigest()[:24]
    return KEY_PREFIX + digest


def default():
    return {'version': SCHEMA_VERSION, 'mode': MODE_AUTO, 'selected': []}


def normalize(raw):
    """Unknown shapes degrade to automatic mode without destroying the stored value."""
    mode = raw.get('mode') if isinstance(raw, dict) else None
    if mode not in (MODE_AUTO, MODE_MANUAL):
        return default()
    selected, seen = [], set()
    values = raw.get('selected')
    if isinstance(values, list):
        for item in values:
            if isinstance(item, bool) or not isinstance(item, (int, str)):
                continue
            text = str(item).strip()
            if not text or len(text) > MAX_ID_LENGTH or text in seen:
                continue
            seen.add(text)
            selected.append(text)
            if len(selected) >= MAX_SELECTED:
                break
    return {'version': SCHEMA_VERSION, 'mode': mode, 'selected': selected}


def load(store, username):
    if store is None:
        return default()
    try:
        return normalize(store.get(scope_key(username)))
    except Exception:
        return default()


def save(store, username, mode, selected):
    value = normalize({'mode': MODE_AUTO if mode != MODE_MANUAL else MODE_MANUAL,
                       'selected': list(selected or ())})
    if store is None:
        return False
    try:
        store.set(scope_key(username), value)
        return True
    except Exception:
        return False


def clear(store, username):
    if store is None:
        return
    try:
        store.remove(scope_key(username))
    except Exception:
        pass


def course_ids(courses):
    """Stable identifiers, independent of display names and list order."""
    return {str(course.get('courseId')) for course in courses if course.get('courseId') is not None}


def wanted_ids(scope, courses):
    """None means automatic mode; otherwise it is the intersection of the choice."""
    if not isinstance(scope, dict) or scope.get('mode') != MODE_MANUAL:
        return None
    present = course_ids(courses)
    return present & {str(value) for value in normalize(scope)['selected']}


def initial_selection(scope, courses, access=None):
    """Course ids to preselect when a user first opens the manual list."""
    known = access or {}
    return [str(course.get('courseId')) for course in courses
            if course.get('courseId') is not None
            and known.get(str(course.get('courseId'))) != 'inactive']
