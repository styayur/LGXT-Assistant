# -*- coding: utf-8 -*-
"""Focus release regression: course access states, per-account scope, statistics truthfulness.

Every course, assignment and credential here is synthetic. No real platform response
is replayed and no real account data is used anywhere in this file.
"""
import time
from types import SimpleNamespace

import flet as ft
import pytest

from mobile.src import dashboard_scope
from mobile.src.lgxt_transport import Outcome, TIMEOUT_MESSAGE
from mobile.src.main import main, ICONS
from mobile.src.study_overview import (
    ACCESS_ACTIVE, ACCESS_INACTIVE, ACCESS_RESTRICTED, ACCESS_UNKNOWN, classify_access, overview,
)
from test_mobile import FixtureClient, Page, controls, find, wait_for
from test_android_network import page_texts
from scripts.synthetic_credentials import FIXTURE_PASSWORD, FIXTURE_USERNAME

from scripts.focus_fixture import (
    COURSE_NAMES, UNBOUND_MESSAGE as UNBOUND, courses, focus_client, graded_works,
)

# ---------------------------------------------------------------- 课程访问状态
@pytest.mark.parametrize('loaded,expected', [
    ((True, []), ACCESS_ACTIVE),
    ((True, graded_works(1)), ACCESS_ACTIVE),
    (Outcome(True, [], kind='ok'), ACCESS_ACTIVE),
    ((True, None), ACCESS_UNKNOWN),
    (Outcome(False, UNBOUND, kind='client', code=0), ACCESS_INACTIVE),
    (Outcome(False, '该课程尚未绑定图书增值码', kind='client'), ACCESS_INACTIVE),
    (Outcome(False, '您还没绑定此图书的增值码！', kind='client'), ACCESS_INACTIVE),
    (Outcome(False, '账号未激活此课程', kind='client'), ACCESS_INACTIVE),
    (Outcome(False, '课程尚未开通', kind='client'), ACCESS_INACTIVE),
    (Outcome(False, '该课程未绑定增值码', kind='client'), ACCESS_INACTIVE),
    (Outcome(False, '尚未激活图书服务', kind='client'), ACCESS_INACTIVE),
    (Outcome(False, '重新绑定后即可使用', kind='client'), ACCESS_UNKNOWN),
    (Outcome(True, [], kind=ACCESS_INACTIVE), ACCESS_INACTIVE),
    (Outcome(False, '获取课程作业失败：HTTP 403（未自动重试）', kind='access'), ACCESS_RESTRICTED),
    (Outcome(False, 'HTTP 403 禁止访问', kind='access'), ACCESS_RESTRICTED),
    (Outcome(False, TIMEOUT_MESSAGE, kind='timeout', retryable=True), ACCESS_UNKNOWN),
    (Outcome(False, '网络错误：连接失败或超时，请检查网络', kind='network', retryable=True),
     ACCESS_UNKNOWN),
    (Outcome(False, '获取课程列表失败：HTTP 401（未自动重试）', kind='auth', auth_invalid=True),
     ACCESS_UNKNOWN),
    (Outcome(False, '服务器返回了非 JSON 内容', kind='server'), ACCESS_UNKNOWN),
    (Outcome(False, '登录已失效，请重新登录', kind='client'), ACCESS_UNKNOWN),
    (Outcome(False, '请求已取消', kind='cancelled', retryable=False), ACCESS_UNKNOWN),
    (Outcome(False, '平台地址为明文 HTTP，已阻止发送凭据', kind='policy'), ACCESS_UNKNOWN),
    (None, ACCESS_UNKNOWN),
    ((), ACCESS_UNKNOWN),
])
def test_access_state_classification(loaded, expected):
    assert classify_access(loaded) == expected


@pytest.mark.parametrize('failure', [
    Outcome(False, 'HTTP 500 服务器错误', kind='server'),
    Outcome(False, TIMEOUT_MESSAGE, kind='timeout', retryable=True),
    Outcome(False, '网络错误：连接失败或超时，请检查网络', kind='network', retryable=True),
    Outcome(False, '获取课程作业失败：HTTP 403（未自动重试）', kind='access', retryable=True),
    Outcome(False, 'HTTP 401 未授权', kind='auth', auth_invalid=True),
    Outcome(False, '返回内容不是 JSON', kind='server'),
])
def test_no_transport_or_permission_failure_becomes_inactive(failure):
    """The forbidden equivalences: only an explicit activation message may say inactive."""
    assert classify_access(failure) != ACCESS_INACTIVE


def test_empty_assignment_list_is_active_not_unactivated():
    """A valid empty course is a loaded course, never an unactivated one."""
    assert classify_access((True, [])) == ACCESS_ACTIVE


def test_unclassified_failure_is_conservatively_unknown():
    """An unknown exception never becomes a definite business state."""
    assert classify_access(Outcome(False, '无法解析的响应', kind='weird')) == ACCESS_UNKNOWN


# ---------------------------------------------------------------- 统计口径
def loader(script):
    def load_works(course_id):
        value = script.get(course_id, script.get(str(course_id), (True, [])))
        if isinstance(value, Exception):
            raise value
        return (True, value) if isinstance(value, list) else value
    return load_works


def focus_result(mode='ok', wanted=None):
    script = {index: graded_works(index) for index in range(1, 6)}
    for index in (6, 7):
        script[index] = Outcome(False, UNBOUND, kind='client')
    if mode == 'network':
        script[3] = Outcome(False, '网络错误：连接失败或超时，请检查网络', kind='network', retryable=True)
    if mode == 'denied':
        script[4] = Outcome(False, '获取课程作业失败：HTTP 403（未自动重试）', kind='access', retryable=True)
    if mode == 'raising':
        script[5] = RuntimeError('synthetic parser defect')
    return overview(courses(), loader(script), wanted)


def test_automatic_mode_counts_only_activated_courses():
    result = focus_result()
    assert result['scope_count'] == 7 and result['selected_count'] == 5
    assert result['total'] == 29 and result['done'] == 29
    assert result['pending'] == []
    assert result['failed'] == 0 and result['failures'] == []
    assert result['inactive_count'] == 2 and result['coverage_complete'] is True
    assert result['automatic'] is True and result['excluded_count'] == 0
    assert set(result['works_by_course']) == {1, 2, 3, 4, 5}
    assert result['selected_count'] == 5 and result['scope_count'] == 7
    assert result['access']['6'] == ACCESS_INACTIVE and result['access']['7'] == ACCESS_INACTIVE
    assert all(result['access'][str(index)] == ACCESS_ACTIVE for index in range(1, 6))


def test_unactivated_courses_keep_names_for_the_course_page():
    result = focus_result()
    assert [item['courseName'] for item in result['inactive']] == ['Zeta', 'Eta']
    assert result['inactive'][0]['message'] == UNBOUND


def test_manual_scope_never_requests_excluded_courses():
    asked = []

    def load_works(course_id):
        asked.append(course_id)
        return ((True, graded_works(course_id)) if course_id <= 3
                else Outcome(False, UNBOUND, kind='client'))

    result = overview(courses(), load_works, {'1', '2'})
    assert asked == [1, 2]
    assert result['scope_count'] == 2 and result['selected_count'] == 2
    assert result['total'] == 12 and result['done'] == 12
    assert result['excluded_count'] == 5 and result['automatic'] is False
    # An excluded course keeps its remembered access state instead of being rewritten.
    assert '6' not in result['access'] and '7' not in result['access']


def test_genuine_failure_blocks_the_completion_claim():
    result = focus_result('network')
    assert result['failed'] == 1 and result['coverage_complete'] is False
    assert result['total'] == 23 and result['done'] == 23
    assert result['failures'][0]['courseId'] == 3
    assert result['failures'][0]['retryable'] is True
    assert result['failures'][0]['kind'] == 'network'
    assert result['inactive_count'] == 2


def test_permission_denial_is_restricted_not_inactive():
    result = focus_result('denied')
    assert result['access']['4'] == ACCESS_RESTRICTED
    assert result['inactive_count'] == 2
    assert result['failed'] == 1 and result['total'] == 23 and result['selected_count'] == 4


def test_raising_loader_is_a_failure_not_a_silent_gap():
    result = focus_result('raising')
    assert result['failed'] == 1 and result['coverage_complete'] is False
    assert result['failures'][0]['kind'] == 'exception'
    assert result['access']['5'] == ACCESS_UNKNOWN


def test_pending_orders_by_deadline_and_keeps_exhausted_attempts():
    script = {1: [
        {'workId': 'unknown', 'grade': None},
        {'workId': 'later', 'grade': None, 'expireTime': '2026-12-01'},
        {'workId': 'broken', 'grade': None, 'expireTime': 'not-a-date'},
        {'workId': 'exhausted', 'grade': None, 'tryTimes': 1, 'times': 1, 'expireTime': '2026-11-20'},
        {'workId': 'graded-zero', 'grade': 0},
    ]}
    result = overview([{'courseId': 1, 'courseName': 'Alpha'}], loader(script))
    assert [work['workId'] for _, work in result['pending']] == ['exhausted', 'later', 'unknown', 'broken']
    assert result['total'] == 5 and result['done'] == 1
    assert result['access']['1'] == ACCESS_ACTIVE
    assert result['selected_count'] == 1


def test_all_metrics_share_the_single_scope_source():
    """Course count, totals, completion, todo list and errors all come from one result."""
    result = focus_result(wanted={'1', '6'})
    assert result['scope_count'] == 2 and result['selected_count'] == 1
    assert len(result['scope_courses']) == result['scope_count']
    assert result['total'] == 6 and result['done'] == 6
    assert result['inactive_count'] == 1 and result['failed'] == 0
    assert len(result['failures']) == result['failed']
    assert sum(len(items) for items in result['works_by_course'].values()) == result['total']


def test_unactivated_course_does_not_stop_other_courses_from_counting():
    script = {index: graded_works(index) for index in (1, 2)}
    script[3] = Outcome(False, UNBOUND, kind='client')
    result = overview([{'courseId': n, 'courseName': f'C{n}'} for n in (1, 2, 3)], loader(script))
    assert result['total'] == 12 and result['coverage_complete'] is True
    assert result['inactive_count'] == 1 and result['scope_count'] == 3
    assert result['selected_count'] == 2


def test_completion_requires_a_non_empty_scope():
    result = overview(courses(), lambda course_id: Outcome(False, UNBOUND, kind='client'), set())
    assert result['scope_count'] == 0 and result['selected_count'] == 0 and result['total'] == 0
    assert result['inactive_count'] == 0 and result['pending'] == []


# ---------------------------------------------------------------- 范围持久化
def test_scope_default_is_automatic():
    assert dashboard_scope.default() == {'version': 1, 'mode': 'auto', 'selected': []}


def test_scope_key_is_stable_and_account_specific():
    assert dashboard_scope.scope_key('alice') == dashboard_scope.scope_key('alice')
    assert dashboard_scope.scope_key('alice') != dashboard_scope.scope_key('bob')
    assert dashboard_scope.scope_key('alice') != dashboard_scope.scope_key('Alice')


def test_scope_key_does_not_store_the_account_name():
    assert FIXTURE_USERNAME not in dashboard_scope.scope_key(FIXTURE_USERNAME)
    assert 'lgxt.dashboard-scope.v1.' in dashboard_scope.scope_key(FIXTURE_USERNAME)


@pytest.mark.parametrize('raw,expected_mode,expected_selected', [
    (None, 'auto', []),
    ({}, 'auto', []),
    ('corrupt', 'auto', []),
    (42, 'auto', []),
    ({'mode': 'telepathy', 'selected': ['1']}, 'auto', []),
    ({'mode': 'manual'}, 'manual', []),
    ({'mode': 'manual', 'selected': None}, 'manual', []),
    ({'mode': 'manual', 'selected': '1'}, 'manual', []),
    ({'mode': 'manual', 'selected': [1, 2, 2, '3', True, None, {}, '']}, 'manual', ['1', '2', '3']),
    ({'mode': 'manual', 'selected': [' 4 ']}, 'manual', ['4']),
    ({'mode': 'manual', 'selected': ['x' * 65]}, 'manual', []),
    ({'mode': 'manual', 'selected': [str(n) for n in range(600)]}, 'manual',
     [str(n) for n in range(400)]),
    ({'version': 99, 'mode': 'manual', 'selected': ['7']}, 'manual', ['7']),
])
def test_normalize_degrades_unknown_shapes(raw, expected_mode, expected_selected):
    value = dashboard_scope.normalize(raw)
    assert value['version'] == 1
    assert value['mode'] == expected_mode
    assert value['selected'] == expected_selected


class DictStore:
    def __init__(self, values=None):
        self.data = dict(values or {})

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self.data[key] = value

    def remove(self, key):
        self.data.pop(key, None)


class BrokenStore:
    def get(self, key):
        raise OSError('storage unavailable')

    def set(self, key, value):
        raise OSError('storage unavailable')

    def remove(self, key):
        raise OSError('storage unavailable')


def test_save_then_load_round_trip():
    store = DictStore()
    assert dashboard_scope.save(store, FIXTURE_USERNAME, 'manual', [3, 1, 3]) is True
    assert dashboard_scope.load(store, FIXTURE_USERNAME) == {
        'version': 1, 'mode': 'manual', 'selected': ['3', '1']}


def test_accounts_do_not_share_a_selection():
    store = DictStore()
    dashboard_scope.save(store, 'alice', 'manual', ['1'])
    assert dashboard_scope.load(store, 'bob') == dashboard_scope.default()
    assert dashboard_scope.load(store, 'alice')['mode'] == 'manual'


def test_manual_zero_selection_is_preserved():
    store = DictStore()
    dashboard_scope.save(store, 'alice', 'manual', [])
    assert dashboard_scope.load(store, 'alice') == {'version': 1, 'mode': 'manual', 'selected': []}
    assert dashboard_scope.wanted_ids({'mode': 'manual', 'selected': []}, courses()) == set()


def test_upgrade_from_old_or_missing_record_starts_automatic():
    assert dashboard_scope.load(DictStore({}), 'alice') == dashboard_scope.default()
    assert dashboard_scope.load(DictStore({dashboard_scope.scope_key('alice'): 'legacy'}),
                                'alice')['mode'] == 'auto'
    assert dashboard_scope.load(DictStore({dashboard_scope.scope_key('alice'): 7}),
                                'alice')['mode'] == 'auto'


def test_broken_storage_degrades_to_automatic():
    assert dashboard_scope.load(BrokenStore(), 'alice') == dashboard_scope.default()
    assert dashboard_scope.save(BrokenStore(), 'alice', 'manual', ['1']) is False


def test_missing_storage_still_returns_a_usable_scope():
    assert dashboard_scope.load(None, 'alice') == dashboard_scope.default()
    assert dashboard_scope.save(None, 'alice', 'manual', ['1']) is False


def test_wanted_ids_drops_removed_courses_and_invalid_ids():
    scope = {'version': 1, 'mode': 'manual', 'selected': ['2', '999', 'bad' * 30]}
    assert dashboard_scope.wanted_ids(scope, courses()) == {'2'}


def test_wanted_ids_is_none_only_for_automatic_mode():
    assert dashboard_scope.wanted_ids({'mode': 'auto', 'selected': ['1']}, courses()) is None
    assert dashboard_scope.wanted_ids({}, courses()) is None


def test_course_ids_use_stable_identifiers_not_display_names():
    ids = dashboard_scope.course_ids([{'courseId': 1, 'courseName': 'Renamed'},
                                      {'courseId': '2'}, {'courseName': 'no id'}])
    assert ids == {'1', '2'}


def test_rename_or_reorder_keeps_the_selection():
    store = DictStore()
    dashboard_scope.save(store, 'alice', 'manual', ['1', '2'])
    scope = dashboard_scope.load(store, 'alice')
    reshuffled = [{'courseId': 2, 'courseName': 'Brand new name'},
                  {'courseId': 1, 'courseName': 'Alpha'}]
    assert dashboard_scope.wanted_ids(scope, reshuffled) == {'1', '2'}


def test_saving_automatic_mode_restores_the_default_effective_scope():
    store = DictStore()
    dashboard_scope.save(store, 'alice', 'manual', ['1', '2'])
    assert dashboard_scope.wanted_ids(dashboard_scope.load(store, 'alice'), courses()) == {'1', '2'}
    # 恢复自动 then 保存 persists automatic mode with the list that was on screen.
    chosen = sorted({'1', '2'} & dashboard_scope.course_ids(courses()))
    assert dashboard_scope.save(store, 'alice', 'auto', chosen) is True
    scope = dashboard_scope.load(store, 'alice')
    assert scope == {'version': 1, 'mode': 'auto', 'selected': ['1', '2']}
    assert dashboard_scope.wanted_ids(scope, courses()) is None


def test_initial_selection_excludes_known_unactivated_only():
    access = {'1': ACCESS_ACTIVE, '2': ACCESS_INACTIVE, '3': ACCESS_RESTRICTED}
    assert dashboard_scope.initial_selection({'mode': 'auto'}, courses(), access) == ['1', '3', '4', '5', '6', '7']
    assert dashboard_scope.initial_selection({'mode': 'auto'}, courses(), None) == ['1', '2', '3', '4', '5', '6', '7']


# ---------------------------------------------------------------- 界面验收
FocusClient = focus_client(FixtureClient)


def sign_in(page):
    find(page, ft.TextField, label='账号').value = FIXTURE_USERNAME
    find(page, ft.TextField, label='密码').value = FIXTURE_PASSWORD
    find(page, ft.Button, text='登录理工学堂').on_click(None)
    wait_for(lambda: page.views[-1].route == '/dashboard' and '刷新作业状态' in page_texts(page))


def open_tab(page, index):
    nav = find(page, ft.NavigationBar)
    nav.selected_index = index
    nav.on_change(SimpleNamespace(control=nav))


def scope_button(page):
    return find(page, ft.IconButton, icon=ICONS.FILTER_ALT_OUTLINED)


@pytest.fixture
def focus_page():
    FocusClient.mode = 'complete'
    FocusClient.work_calls = []
    page = Page()
    main(page, FocusClient, page.client_storage)
    sign_in(page)
    return page


def label(control):
    for attr in ('text', 'value', 'content'):
        found = getattr(control, attr, None)
        if isinstance(found, str) and found:
            return found
    return ''


def buttons(page, text_prefix=''):
    return [control for control in controls(page)
            if isinstance(control, ft.OutlinedButton) and label(control).startswith(text_prefix)]


def checkbox_for(page, name):
    for control in controls(page):
        if isinstance(control, ft.ListTile) and label(control.title) == name:
            return control.leading
    raise AssertionError(f'course row {name} is missing')


def test_home_reports_only_counted_courses(focus_page):
    texts = page_texts(focus_page)
    assert '0 项未完成' in texts
    assert '全部课程 · 其中 5 门已统计 · 作业 29/29 已完成' in texts
    assert '当前所选课程的作业均已完成。' in texts
    assert '2 门课程尚未激活，未计入统计。' in texts
    assert '门所选课程暂未加载' not in texts


def test_home_has_no_resident_plaintext_http_notice(focus_page):
    for index in (0, 1, 2, 3):
        open_tab(focus_page, index)
        time.sleep(0.05)
        assert 'HTTP 明文兼容' not in page_texts(focus_page)
        assert '理解风险' not in page_texts(focus_page).replace('理解风险，允许明文 HTTP', '')
    open_tab(focus_page, 0)


def test_unactivated_courses_get_no_home_retry_button(focus_page):
    assert buttons(focus_page, '重试') == []
    assert [label(control) for control in buttons(focus_page)] == ['刷新作业状态']
    assert 'Zeta' not in page_texts(focus_page) and 'Eta' not in page_texts(focus_page)


def test_course_page_still_lists_all_seven_courses(focus_page):
    open_tab(focus_page, 1)
    wait_for(lambda: 'Eta' in page_texts(focus_page))
    for name in COURSE_NAMES:
        assert name in page_texts(focus_page)
    assert '未激活' in page_texts(focus_page)


def test_unactivated_course_detail_is_not_an_error(focus_page):
    open_tab(focus_page, 1)
    wait_for(lambda: 'Eta' in page_texts(focus_page))
    entry = next(control for control in controls(focus_page)
                 if isinstance(control, ft.Container) and control.ink
                 and 'Eta' in repr([row.value for row in control.content.controls[1].controls]))
    entry.on_click(None)
    page = focus_page
    wait_for(lambda: page.views[-1].route == '/works')
    wait_for(lambda: '重新检查激活状态' in page_texts(page))
    assert '尚未激活' in page_texts(page)
    assert '您还没绑定此图书的增值码' in page_texts(page)
    assert '重试此课程' not in page_texts(page)


def test_scope_change_uses_cache_and_never_reprobes_unactivated(focus_page):
    FocusClient.work_calls = []
    scope_button(focus_page).on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/scope')
    group = find(focus_page, ft.RadioGroup)
    group.value = 'manual'
    group.on_change(SimpleNamespace(control=group))
    wait_for(lambda: any(isinstance(control, ft.Checkbox) and not control.disabled
                         for control in controls(focus_page)))
    assert [label(row.title) for row in controls(focus_page)
            if isinstance(row, ft.ListTile) and not row.leading.value] == ['Zeta', 'Eta']
    alpha = checkbox_for(focus_page, 'Alpha')
    alpha.value = False
    alpha.on_change(SimpleNamespace(control=alpha))
    find(focus_page, ft.Button, text='保存').on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/dashboard'
             and '已选 4 门课程' in page_texts(focus_page))
    assert '23/23' in page_texts(focus_page)
    assert '已加载作业均已完成，部分课程尚未统计。' in page_texts(focus_page)
    assert '当前所选课程的作业均已完成。' not in page_texts(focus_page)
    assert 6 not in FocusClient.work_calls and 7 not in FocusClient.work_calls


def test_manual_empty_selection_is_honoured(focus_page):
    scope_button(focus_page).on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/scope')
    group = find(focus_page, ft.RadioGroup)
    group.value = 'manual'
    group.on_change(SimpleNamespace(control=group))
    for control in [row.leading for row in controls(focus_page)
                    if isinstance(row, ft.ListTile) and row.leading.value]:
        control.value = False
        control.on_change(SimpleNamespace(control=control))
    find(focus_page, ft.Button, text='保存').on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/dashboard'
             and '尚未选择要统计的课程' in page_texts(focus_page))
    assert '0 项未完成' in page_texts(focus_page)
    assert '当前所选课程的作业均已完成' not in page_texts(focus_page)


def test_restore_automatic_mode_from_the_picker(focus_page):
    scope_button(focus_page).on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/scope')
    group = find(focus_page, ft.RadioGroup)
    group.value = 'manual'
    group.on_change(SimpleNamespace(control=group))
    find(focus_page, ft.Button, text='保存').on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/dashboard'
             and '已选 5 门课程' in page_texts(focus_page))
    scope_button(focus_page).on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/scope')
    find(focus_page, ft.TextButton, text='恢复自动').on_click(None)
    find(focus_page, ft.Button, text='保存').on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/dashboard'
             and '全部课程' in page_texts(focus_page))
    assert '当前所选课程的作业均已完成。' in page_texts(focus_page)


def test_selection_survives_a_restart_and_account_isolation(focus_page):
    storage = focus_page.client_storage
    scope_button(focus_page).on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/scope')
    group = find(focus_page, ft.RadioGroup)
    group.value = 'manual'
    group.on_change(SimpleNamespace(control=group))
    alpha = checkbox_for(focus_page, 'Beta')
    alpha.value = False
    alpha.on_change(SimpleNamespace(control=alpha))
    find(focus_page, ft.Button, text='保存').on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/dashboard'
             and '已选 4 门课程' in page_texts(focus_page))

    # Another account's stored choice must not leak into this one.
    dashboard_scope.save(storage, 'another-student', 'manual', ['1'])

    FocusClient.mode = 'complete'
    second = Page()
    main(second, FocusClient, storage)
    sign_in(second)
    wait_for(lambda: '已选 4 门课程' in page_texts(second))
    assert '23/23' in page_texts(second)


def test_newly_activated_course_returns_after_a_refresh(focus_page):
    open_tab(focus_page, 1)
    wait_for(lambda: 'Eta' in page_texts(focus_page))
    FocusClient.mode = 'activated'
    open_tab(focus_page, 0)
    wait_for(lambda: '刷新作业状态' in page_texts(focus_page))
    assert '尚未激活' not in page_texts(focus_page)
    assert '全部课程 · 已加载作业 29/31 已完成' in page_texts(focus_page)
    assert 'Assignment 0' in page_texts(focus_page)
    assert '2 项未完成' in page_texts(focus_page)
    assert '尚未激活' not in page_texts(focus_page)


def test_real_load_failure_is_aggregated_with_details(focus_page):
    FocusClient.mode = 'network'
    find(focus_page, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    wait_for(lambda: '门所选课程暂未加载' in page_texts(focus_page))
    assert '1 门所选课程暂未加载，统计不完整，不能视为全部完成。' in page_texts(focus_page)
    assert 'Gamma：网络错误：连接失败或超时，请检查网络' in page_texts(focus_page)
    assert [label(control) for control in buttons(focus_page, '重试')] == ['重试 Gamma']
    assert '当前所选课程的作业均已完成' not in page_texts(focus_page)
    assert '2 门课程尚未激活，未计入统计。' in page_texts(focus_page)


def test_timeout_retry_is_offered_and_unactivated_is_not(focus_page):
    FocusClient.mode = 'timeout'
    find(focus_page, ft.OutlinedButton, text='刷新作业状态').on_click(None)
    wait_for(lambda: '不能视为全部完成' in page_texts(focus_page))
    retried = buttons(focus_page, '重试')
    assert [label(control) for control in retried] == ['重试 Gamma']
    for control in retried:
        control.on_click(None)
        break
    wait_for(lambda: '刷新作业状态' in page_texts(focus_page))
    assert FocusClient.work_calls.count(3) >= 2


def test_scope_choice_survives_logout_and_relogin(focus_page):
    scope_button(focus_page).on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/scope')
    group = find(focus_page, ft.RadioGroup)
    group.value = 'manual'
    group.on_change(SimpleNamespace(control=group))
    find(focus_page, ft.Button, text='保存').on_click(None)
    wait_for(lambda: '已选 5 门课程' in page_texts(focus_page))
    open_tab(focus_page, 3)
    wait_for(lambda: '会话已登录' in page_texts(focus_page))
    find(focus_page, ft.Button, text='退出登录并清除设备会话').on_click(None)
    wait_for(lambda: focus_page.views[-1].route == '/login')
    sign_in(focus_page)
    wait_for(lambda: '已选 5 门课程' in page_texts(focus_page))
    assert '29/29' in page_texts(focus_page)


def test_settings_shows_the_true_connection_state(focus_page):
    open_tab(focus_page, 3)
    wait_for(lambda: '会话已登录' in page_texts(focus_page))
    assert '当前连接  HTTPS 已加密' in page_texts(focus_page)
    assert '首页统计范围' in page_texts(focus_page)
    # The home filter icon is the only entry; settings explains the scope without duplicating it.
    assert '选择要统计的课程' not in page_texts(focus_page)
    assert '在首页待办卡片右上角的筛选图标中调整' in page_texts(focus_page)
    assert '手动模式：已选择' in page_texts(focus_page) or '自动模式' in page_texts(focus_page)


def test_the_scope_entry_exists_once_and_only_on_the_home_page(focus_page):
    def entries():
        return [control for control in controls(focus_page) if isinstance(control, ft.IconButton)
                and control.icon == ICONS.FILTER_ALT_OUTLINED]

    open_tab(focus_page, 0)
    wait_for(lambda: '学习待办' in page_texts(focus_page))
    assert len(entries()) == 1
    for index in (1, 2, 3):
        open_tab(focus_page, index)
        wait_for(lambda index=index: index != 3 or '会话已登录' in page_texts(focus_page))
        assert not entries(), f'tab {index} duplicates the statistics-scope entry'


def test_settings_keeps_the_plaintext_notice_out_of_the_home_page():
    FocusClient.mode = 'complete'

    class InsecureClient(FocusClient):
        insecure = True
        allow_insecure = False

    page = Page()
    main(page, InsecureClient, page.client_storage)
    find(page, ft.Checkbox, label='理解风险，允许明文 HTTP').value = True
    sign_in(page)
    assert 'HTTP 明文兼容' not in page_texts(page)
    open_tab(page, 3)
    wait_for(lambda: '会话已登录' in page_texts(page))
    assert 'HTTP 明文兼容' in page_texts(page)
    assert '当前连接  HTTP 明文（未加密）' in page_texts(page)
    assert 'HTTPS 已加密' not in page_texts(page)
    assert '风险确认只表示允许明文传输，不代表连接已加密。' in page_texts(page)


def test_consent_choice_is_bound_to_the_origin_and_never_stores_a_password(focus_page):
    storage = focus_page.client_storage
    assert storage.get('lgxt.http_compat') is None
    assert storage.get('lgxt.pass') is None
    stored = {key: value for key, value in storage.data.items() if not key.startswith('question.')}
    assert FIXTURE_PASSWORD not in repr(stored)
    for key, value in stored.items():
        assert 'fixture' not in repr(value) or key == 'lgxt.user', key
    origin = storage.get('lgxt.http_origin')
    assert origin is None or origin.startswith('http')
