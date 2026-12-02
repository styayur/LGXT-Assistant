# -*- coding: utf-8 -*-
"""Fault injection for bounded refresh, session retention and partial coverage."""
import threading
import time
from types import SimpleNamespace

import flet as ft
import pytest
import requests

from mobile.src.lgxt_transport import APIClient, Deadline, Outcome, TIMEOUT_MESSAGE
from mobile.src.main import main
from mobile.src.study_overview import overview
from test_mobile import FixtureClient, Page, find, wait_for


class ScriptedResponse:
    def __init__(self, status=200, payload=None, headers=None):
        self.status_code = status
        self._payload = payload if payload is not None else {}
        self.headers = headers or {}
        self.closed = False

    def close(self):
        self.closed = True

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class ScriptedSession:
    def __init__(self, responder):
        self.responder = responder
        self.headers = {}
        self.cookies = requests.cookies.RequestsCookieJar()
        self.calls = []
        self.closed = False

    def post(self, url, headers=None, data=None, timeout=None, **kwargs):
        self.calls.append({'url': url, 'data': data, 'timeout': timeout})
        return self.responder(url, data, timeout)

    def close(self):
        self.closed = True


def client(responder, retries=0):
    api = APIClient('https://platform.example/api', retries=retries)
    api.session = ScriptedSession(responder)
    api.headers['Authorization'] = 'synthetic-token'
    return api


def test_dns_failure_is_retryable_and_does_not_invalidate_auth():
    def respond(url, data, timeout):
        raise requests.exceptions.ConnectionError('synthetic name resolution failure')

    api = client(respond, retries=0)
    started = time.monotonic()
    result = api.get_my_courses(deadline=Deadline(0.8))
    assert not result[0]
    assert result.kind == 'network' and result.retryable and not result.auth_invalid
    assert api.authentication_rejected is False
    assert api.headers['Authorization'] == 'synthetic-token'
    assert time.monotonic() - started < 2


def test_stalled_transport_stops_at_deadline():
    def respond(url, data, timeout):
        time.sleep(sum(timeout) + 0.05)
        raise requests.exceptions.Timeout('synthetic stall')

    api = client(respond)
    started = time.monotonic()
    result = api.get_user_info(deadline=Deadline(0.4))
    elapsed = time.monotonic() - started
    assert result.kind == 'timeout' and result.retryable and not result.auth_invalid
    assert TIMEOUT_MESSAGE in result[1]
    assert elapsed < 1.5


def test_server_error_retries_then_stays_authenticated():
    calls = {'n': 0}

    def respond(url, data, timeout):
        calls['n'] += 1
        if calls['n'] < 3:
            return ScriptedResponse(503, {'code': 1, 'msg': 'busy'})
        return ScriptedResponse(200, {'code': 0, 'data': []})

    api = client(respond, retries=2)
    result = api.get_my_courses(deadline=Deadline(3))
    assert result[0] is True and result[1] == []
    assert calls['n'] == 3 and not api.authentication_rejected


def test_only_session_endpoints_prove_auth_invalid():
    denied = client(lambda url, data, timeout: ScriptedResponse(403, {'code': 1, 'msg': 'no'}))
    course = denied.get_course_works(9, deadline=Deadline(1))
    assert course.kind == 'access' and not course.auth_invalid
    expired = client(lambda url, data, timeout: ScriptedResponse(401, {'code': -1, 'msg': 'expired'}))
    session = expired.get_my_courses(deadline=Deadline(1))
    assert session.auth_invalid and expired.authentication_rejected
    business = client(lambda url, data, timeout: ScriptedResponse(200, {'code': -1, 'msg': '课程不可用'}))
    works = business.get_course_works(3, deadline=Deadline(1))
    assert not works.auth_invalid and works.kind == 'client'


def test_cancel_beats_a_blocked_read_without_dropping_token():
    started = threading.Event()

    def respond(url, data, timeout):
        started.set()
        time.sleep(0.3)
        raise requests.exceptions.ConnectionError('synthetic closed socket')

    api = client(respond, retries=2)
    holder = {}

    def run():
        holder['result'] = api.get_my_courses(deadline=Deadline(2))

    threading.Thread(target=run, daemon=True).start()
    assert started.wait(1)
    api.cancel()
    for _ in range(50):
        if 'result' in holder:
            break
        time.sleep(0.02)
    result = holder['result']
    assert result.kind == 'cancelled' and not result.auth_invalid
    assert api.headers['Authorization'] == 'synthetic-token'


def test_malformed_empty_and_rate_limit_are_distinct():
    missing = client(lambda url, data, timeout: ScriptedResponse(200, {'msg': 'x'}))
    bad = missing.get_course_works(1, deadline=Deadline(1))
    assert bad.kind == 'server' and not bad.auth_invalid
    empty = client(lambda url, data, timeout: ScriptedResponse(200, {'code': 0, 'data': []}))
    assert empty.get_course_works(1) == (True, [])
    calls = {'n': 0}

    def respond(url, data, timeout):
        calls['n'] += 1
        if calls['n'] == 1:
            return ScriptedResponse(429, {'code': 1, 'msg': 'slow down'}, headers={'Retry-After': '0'})
        return ScriptedResponse(200, {'code': 0, 'data': [{'workId': 1}]})

    limited = client(respond, retries=1)
    result = limited.get_course_works(1, deadline=Deadline(2))
    assert result[0] is True and calls['n'] == 2


def test_overview_keeps_successes_and_rejects_false_completion():
    courses = [
        {'courseId': 1, 'courseName': 'Loaded'},
        {'courseId': 2, 'courseName': 'Denied'},
        {'courseId': 3, 'courseName': 'Empty'},
    ]

    def load(course_id):
        if course_id == 1:
            return True, [{'workId': 1, 'grade': 100}]
        if course_id == 2:
            return Outcome(False, '获取课程作业失败：HTTP 403', kind='access', retryable=True)
        if course_id == 3:
            return True, []
        raise RuntimeError('synthetic parser')

    result = overview(courses, load)
    assert result['loaded_courses'] == 2
    assert result['done'] == 1 and result['total'] == 1
    assert result['coverage_complete'] is False
    assert result['failures'][0]['kind'] == 'access'
    assert result['failures'][0]['courseId'] == 2
    # A valid empty course is loaded, not counted as complete work or as a failure.
    assert 3 in result['works_by_course'] and result['works_by_course'][3] == []


class DashboardClient(FixtureClient):
    mode = 'ok'
    started = None
    release = None
    cancelled = 0

    def __init__(self):
        super().__init__()
        self.headers = {}

    def cancel(self):
        type(self).cancelled += 1
        if type(self).release:
            type(self).release.set()

    def get_my_courses(self, deadline=None):
        mode = type(self).mode
        if mode == 'stall':
            type(self).started.set()
            type(self).release.wait(2)
            return Outcome(False, 'stalled', kind='network', retryable=True)
        if mode == 'offline':
            return Outcome(False, '网络错误：连接失败或超时，请检查网络', kind='network', retryable=True)
        if mode == 'timeout':
            return Outcome(False, TIMEOUT_MESSAGE, kind='timeout', retryable=True)
        if mode == 'server':
            return Outcome(False, '网络错误：连接失败或超时，请检查网络', kind='server', retryable=True)
        if mode == 'auth':
            return Outcome(False, '获取课程列表失败：HTTP 401（未自动重试）', kind='auth', auth_invalid=True)
        if mode == 'partial':
            return True, [
                {'courseId': 1, 'courseName': 'Loaded course'},
                {'courseId': 2, 'courseName': 'Blocked course'},
            ]
        if mode == 'empty':
            return True, [{'courseId': 4, 'courseName': 'Empty course'}]
        if mode == 'done':
            return True, [{'courseId': 5, 'courseName': 'Done course'}]
        if mode == 'recovered':
            return True, [
                {'courseId': 1, 'courseName': 'Loaded course'},
                {'courseId': 2, 'courseName': 'Blocked course'},
            ]
        return True, [{'courseId': 1, 'courseName': 'Synthetic physics course'}]

    def get_course_works(self, course_id, deadline=None):
        mode = type(self).mode
        if mode == 'partial' and course_id == 2:
            return Outcome(False, '获取课程作业失败：HTTP 403（未自动重试）', kind='access', retryable=True)
        if mode == 'partial' and course_id == 1:
            return True, [{
                'workId': 2, 'workName': 'Open work', 'grade': None,
                'expireTime': '2026-12-31', 'tryTimes': 3, 'times': 1,
            }]
        if mode == 'empty':
            return True, []
        if mode == 'done':
            return True, [{
                'workId': 8, 'workName': 'Finished work', 'grade': 100,
                'tryTimes': 1, 'times': 1, 'expireTime': '2026-12-31',
            }]
        if mode == 'recovered' and course_id == 2:
            return True, []
        if mode == 'recovered' and course_id == 1:
            return True, [{
                'workId': 2, 'workName': 'Open work', 'grade': None,
                'expireTime': '2026-12-31', 'tryTimes': 3, 'times': 1,
            }]
        if mode in ('offline', 'timeout', 'server', 'auth', 'stall'):
            return Outcome(False, '课程作业加载失败', kind='network', retryable=True)
        return super().get_course_works(course_id)


def page_texts(page):
    values = []
    from test_mobile import controls
    for control in controls(page):
        content = getattr(control, 'content', None)
        if isinstance(content, str):
            values.append(content)
        for attr in ('value', 'text'):
            value = getattr(control, attr, None)
            if isinstance(value, str):
                values.append(value)
    return '\n'.join(values)


def login(page):
    from scripts.synthetic_credentials import FIXTURE_PASSWORD, FIXTURE_USERNAME
    find(page, ft.TextField, label='账号').value = FIXTURE_USERNAME
    find(page, ft.TextField, label='密码').value = FIXTURE_PASSWORD
    find(page, ft.Button, text='登录理工学堂').on_click(None)
    wait_for(lambda: page.views[-1].route == '/dashboard' and 'LOADING' not in page_texts(page))


def open_settings(page):
    nav = find(page, ft.NavigationBar)
    nav.selected_index = 3
    nav.on_change(SimpleNamespace(control=nav))
    wait_for(lambda: page.views[-1].route == '/settings')


@pytest.fixture
def dashboard(monkeypatch):
    import mobile.src.main as app
    monkeypatch.setattr(app, 'DASHBOARD_DEADLINE_SECONDS', 0.35)
    DashboardClient.mode = 'ok'
    DashboardClient.cancelled = 0
    DashboardClient.started = threading.Event()
    DashboardClient.release = threading.Event()
    page = Page()
    main(page, DashboardClient, page.client_storage)
    login(page)
    return page


@pytest.mark.parametrize('mode', ['offline', 'timeout', 'server'])
def test_transient_refresh_keeps_session(dashboard, mode):
    DashboardClient.mode = mode
    find(dashboard, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    wait_for(lambda: '登录会话仍保留' in page_texts(dashboard))
    assert dashboard.views[-1].route == '/dashboard'
    assert '重试刷新' in page_texts(dashboard)
    assert '上次加载的' in page_texts(dashboard)
    open_settings(dashboard)
    assert 'AUTH  token' in page_texts(dashboard)


def test_confirmed_auth_failure_returns_to_login(dashboard):
    DashboardClient.mode = 'auth'
    find(dashboard, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    wait_for(lambda: dashboard.views[-1].route == '/login')
    assert 'HTTP 401' in page_texts(dashboard)
    assert 'token' not in page_texts(dashboard)


def test_stalled_refresh_reaches_a_terminal_retry(dashboard):
    DashboardClient.mode = 'stall'
    find(dashboard, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    assert DashboardClient.started.wait(1)
    wait_for(lambda: '登录会话仍保留' in page_texts(dashboard) or '重试刷新' in page_texts(dashboard))
    assert dashboard.views[-1].route == '/dashboard'
    assert DashboardClient.cancelled >= 1


def test_logout_during_refresh_is_not_overwritten(dashboard):
    DashboardClient.mode = 'stall'
    DashboardClient.release.clear()
    DashboardClient.started.clear()
    find(dashboard, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    assert DashboardClient.started.wait(1)
    open_settings(dashboard)
    find(dashboard, ft.Button, text='退出登录并清除设备会话').on_click(None)
    assert dashboard.views[-1].route == '/login'
    DashboardClient.release.set()
    time.sleep(0.2)
    assert dashboard.views[-1].route == '/login'
    assert DashboardClient.cancelled >= 1


def test_navigation_during_refresh_discards_stale_dashboard(dashboard):
    DashboardClient.mode = 'stall'
    DashboardClient.release.clear()
    DashboardClient.started.clear()
    find(dashboard, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    assert DashboardClient.started.wait(1)
    open_settings(dashboard)
    DashboardClient.release.set()
    time.sleep(0.2)
    assert dashboard.views[-1].route == '/settings'
    assert 'AUTH  token' in page_texts(dashboard)


def test_partial_failure_is_retryable_and_not_all_complete(dashboard):
    DashboardClient.mode = 'partial'
    find(dashboard, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    wait_for(lambda: '不能视为全部完成' in page_texts(dashboard))
    assert 'Blocked course' in page_texts(dashboard)
    assert '已加载的作业均已完成' not in page_texts(dashboard)
    DashboardClient.mode = 'recovered'
    find(dashboard, ft.OutlinedButton, text='重试 Blocked course').on_click(None)
    wait_for(lambda: '不能视为全部完成' not in page_texts(dashboard))
    assert 'Open work' in page_texts(dashboard)
    assert '暂无作业' not in page_texts(dashboard)


def test_valid_empty_course_is_not_called_complete(dashboard):
    DashboardClient.mode = 'empty'
    find(dashboard, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    wait_for(lambda: '暂无作业' in page_texts(dashboard))
    assert '全部完成' not in page_texts(dashboard)
    assert dashboard.views[-1].route == '/dashboard'


def test_complete_coverage_can_say_loaded_work_is_done(dashboard):
    DashboardClient.mode = 'done'
    find(dashboard, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    wait_for(lambda: '已加载的作业均已完成' in page_texts(dashboard))
    assert '不能视为全部完成' not in page_texts(dashboard)
