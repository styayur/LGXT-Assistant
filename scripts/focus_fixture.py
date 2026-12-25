"""Synthetic Focus scenario: 7 courses, 5 activated with 29 assignments, 2 without a bound 增值码.

Only imported by tests and verification scripts. Every value here is public dummy data;
no real account, course, assignment or platform response is represented.
"""
from mobile.src.lgxt_transport import Outcome, TIMEOUT_MESSAGE

UNBOUND_MESSAGE = '获取课程作业失败：您还没绑定此图书的增值码！'
NETWORK_MESSAGE = '网络错误：连接失败或超时，请检查网络'
COURSE_NAMES = ['Alpha', 'Beta', 'Gamma', 'Delta', 'Epsilon', 'Zeta', 'Eta']
WORK_COUNTS = [6, 6, 6, 6, 5]          # 29 assignments across the five activated courses
MODES = ('complete', 'pending', 'network', 'timeout', 'restricted', 'activated')


def courses():
    return [{'courseId': index, 'courseName': name} for index, name in enumerate(COURSE_NAMES, 1)]


def graded_works(course_index):
    return [{'workId': f'{course_index}-{number}', 'workName': f'Assignment {number}',
             'grade': 90, 'tryTimes': 2, 'times': 2, 'expireTime': '2026-12-31'}
            for number in range(WORK_COUNTS[course_index - 1])]


def open_works(course_index, count=2):
    return [{'workId': f'{course_index}-open-{number}', 'workName': f'Assignment {number}',
             'grade': None, 'tryTimes': 3, 'times': 1, 'expireTime': f'2026-12-2{number}'}
            for number in range(count)]


def focus_client(base):
    """Build a deterministic fixture client on top of an existing synthetic client."""
    class Focus(base):
        mode = 'complete'
        work_calls = []

        def __init__(self):
            super().__init__()
            self.headers = {}

        def cancel(self):
            pass

        def get_my_courses(self, deadline=None):
            return True, courses()

        def get_course_works(self, course_id, deadline=None):
            Focus.work_calls.append(course_id)
            if course_id in (6, 7):
                if Focus.mode == 'activated':
                    return True, open_works(course_id, 1)
                return Outcome(False, UNBOUND_MESSAGE, kind='client')
            if Focus.mode == 'network' and course_id == 3:
                return Outcome(False, NETWORK_MESSAGE, kind='network', retryable=True)
            if Focus.mode == 'timeout' and course_id == 3:
                return Outcome(False, TIMEOUT_MESSAGE, kind='timeout', retryable=True)
            if Focus.mode == 'restricted' and course_id == 4:
                return Outcome(False, '获取课程作业失败：HTTP 403（未自动重试）',
                               kind='access', retryable=True)
            if Focus.mode == 'pending' and course_id == 1:
                return True, open_works(1) + graded_works(1)[2:]
            return True, graded_works(course_id)

    return Focus
