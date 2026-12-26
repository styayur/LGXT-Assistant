"""Synthetic failure paths for Continuity. Never contact a server."""
import io
import json
import threading
import time
import zipfile
from datetime import datetime
from types import SimpleNamespace

import flet as ft
import pytest
import requests

from mobile.src import continuity, deadlines, notebook
from mobile.src.lgxt_transport import Outcome
from mobile.src.local_store import LocalStore
from mobile.src.main import main
from mobile.src.question_documents import validate_document
from mobile.src.session_state import encode_session
from mobile.src.study_overview import overview
from scripts.check_android_metadata import verify_native_libraries
from test_android_network import page_texts
from test_android_session import AsyncPage, SecureStore, authenticated
from test_mobile import FixtureClient, Page, find, wait_for


COURSE = dict(courseId=1, courseName='中文,课程;甲\n乙', username='private')
WORK = dict(workId=2, workName='A\\B;,' + '学习' * 50, expireTime='2027-01-01 08:00',
            answer='private', token='private', imgurl='private', grade=None)
NOW = datetime(2026, 12, 31, 23, 30, tzinfo=deadlines.CAMPUS)


@pytest.mark.parametrize('stamp,group', [
    ('2026-12-31T15:29:59Z', '已逾期'), ('2026-12-31 23:59', '今日截止'),
    ('2026-12-31T23:30+08:00', '今日截止'), ('2027-01-03 23:59', '即将截止'),
    ('2027-01-04 00:00', '未来作业'), ('2027-02-29 00:00', '截止时间未知'),
    ('2026-12-31', '截止时间未知'), (None, '截止时间未知'),
    ('2026-12-31T24:10+01:00', '截止时间未知'), (123, '截止时间未知'),
    ('2026-12-31 01:00+14:01', '截止时间未知')])
def test_deadline(stamp, group):
    assert deadlines.describe(stamp, NOW)[0] == group


def test_calendar_unicode_crlf_fold_stable_uid_no_answer():
    pair = COURSE, WORK
    raw, skipped = deadlines.calendar([pair, pair, (COURSE, dict(workId=3))], 'private', NOW)
    assert skipped == 1 and raw.endswith(b'END:VCALENDAR\r\n')
    assert raw.count(b'BEGIN:VEVENT') == 1 and b'private' not in raw
    assert all(len(line) <= 75 and isinstance(line.decode(), str) for line in raw.split(b'\r\n'))
    text = raw.replace(b'\r\n ', b'').decode()
    assert 'DTSTART:20270101T000000Z' in text and 'DTSTAMP:20261231T153000Z' in text
    assert r'中文\,课程\;甲\n乙' in text and r'A\\B\;\,' in text
    uid = next(line for line in raw.splitlines() if line.startswith(b'UID:'))
    renamed = (COURSE, WORK | {'workName': 'changed', 'expireTime': '2027-01-02 09:00'})
    assert uid in deadlines.calendar([renamed], 'private')[0]
    assert uid not in deadlines.calendar([renamed], 'other')[0]
    with pytest.raises(ValueError):
        deadlines.calendar([(COURSE, dict(workId=2))], 'private')


def test_failed_course_history_is_never_counted_as_success():
    courses = [COURSE, dict(courseId=2)]
    initial = overview(courses, lambda _: (True, [WORK]))
    data = continuity.snapshot(courses, initial, now=5)
    assert 'private' not in json.dumps(data)
    partial = overview(courses, lambda i: (True, []) if i == 1 else Outcome(False, 'offline', kind='network'))
    latest = continuity.snapshot(courses, partial, data, now=50)
    assert latest['complete'] == 5 and partial['failed'] == 1
    assert latest['rows']['2']['at'] == 5 and latest['rows']['1']['works'] == []
    cached = continuity.restore(json.loads(json.dumps(latest)), {})[1]
    assert cached['cached'] and cached['pending'][0][0]['courseId'] == 2
    assert '已过期' in continuity.label(latest, True, False)
    restricted = overview(courses, lambda _: Outcome(False, 'denied', kind='access'))
    assert 'works' not in continuity.snapshot(courses, restricted, latest)['rows']['2']


@pytest.mark.parametrize('invalid', [None, {}, {'version': 2}, {'version': 1, 'rows': [], 'checked': 1},
                                     {'version': 1, 'rows': {'2': None}, 'checked': 1}])
def test_bad_snapshot(invalid):
    assert not continuity.restore(invalid, {})


@pytest.mark.parametrize('bad', [[{}], [None], [{'workId': True}], [{'workId': 1}, {'workId': '1'}]])
def test_malformed_rows_cannot_certify_completion(bad):
    assert not continuity.valid_list(bad, 'workId')


def test_cold_offline_zero_and_manual_revalidation(tmp_path):
    class Client(FixtureClient):
        base_url = 'https://platform.example/api'
        online = False
        def __init__(self):
            super().__init__()
            self.session = requests.Session()
        def get_user_info(self):
            return self.online, {}
        def get_course_works(self, *args):
            return True, []

    store = LocalStore(tmp_path)
    user = 'synthetic-user'
    secure = SecureStore(encode_session(authenticated(), user))
    owner = continuity.namespace(Client.base_url, user)
    cache = LocalStore(tmp_path / 'accounts' / owner / 'dashboard')
    data = continuity.snapshot([COURSE], overview([COURSE], lambda _: (True, [WORK | {'grade': 90}])))
    cache.set('snapshot.' + owner, data)
    page = AsyncPage()
    main(page, Client, store, secure)
    assert '缓存中无待办' in page_texts(page) and '均已完成' not in page_texts(page)
    assert '历史缓存' in page_texts(page) and '当前状态未验证' in page_texts(page)
    Client.online = True
    find(page, ft.OutlinedButton, text='重试刷新').on_click(None)
    wait_for(lambda: '暂无作业' in page_texts(page))
    assert '平台数据' in page_texts(page)


def doc(note='first'):
    return validate_document(dict(schemaVersion=1, courseId=1, workId=2,
                                  questionId=3, solutionMarkdown=note, courseName='物理'))


def test_unassigned_notes_are_never_adopted(tmp_path):
    original = LocalStore(tmp_path)
    key = notebook.key_for(doc())
    original.save_document(key, doc('legacy'))
    before = original.path.read_bytes()
    for origin, name in [('https://one', 'a'), ('https://one', 'b'), ('https://two', 'a')]:
        account = LocalStore(tmp_path / 'accounts' / continuity.namespace(origin, name))
        assert account.get(key) is None
        account.save_document(key, doc(name))
        assert account.get(key)['solutionMarkdown'] == name
    assert original.path.read_bytes() == before and original.get(key)['solutionMarkdown'] == 'legacy'


def test_draft_survives_abrupt_stop_and_stale_timer(tmp_path):
    store = LocalStore(tmp_path)
    text = ['a']
    read = lambda: dict(solutionMarkdown=text[0])
    events = []
    editor = notebook.Editor(store, doc(), read, lambda *args: events.append(args), 60)
    editor.change()
    sequence = editor.generation
    text[0] = '最后的修改'
    editor.change()
    assert not editor.save(sequence)
    editor.timer.cancel()  # simulate a process dying before debounce
    page = Page()
    main(page, FixtureClient, LocalStore(tmp_path))
    find(page, ft.TextButton, text='离线打开本地资料').on_click(None)
    find(page, ft.TextButton, text='打开本地笔记').on_click(None)
    assert '已恢复草稿' in page_texts(page)
    assert find(page, ft.TextField, label='解答笔记（Markdown）').value == text[0]
    page.on_view_pop()
    assert LocalStore(tmp_path).get(editor.key)['solutionMarkdown'] == text[0]
    assert not store.drafts().documents()


def test_delayed_disk_write_and_new_edit(tmp_path, monkeypatch):
    store = LocalStore(tmp_path)
    text, events = ['a'], []
    entered, release = threading.Event(), threading.Event()
    save = store.save_document
    def slow(*args):
        entered.set()
        assert release.wait(2)
        save(*args)
    monkeypatch.setattr(store, 'save_document', slow)
    editor = notebook.Editor(store, doc(), lambda: dict(solutionMarkdown=text[0]),
                             lambda *args: events.append(args), .03)
    editor.change()
    assert entered.wait(2)
    text[0] = 'b'
    release.set()
    editor.change()
    wait_for(lambda: (store.get(editor.key) or {}).get('solutionMarkdown') == 'b')
    assert editor.flush(close=True)
    assert store.get(editor.key + '.previous')['solutionMarkdown'] == 'a'
    assert not editor.save() and events[-1][1] == 'saved'


@pytest.mark.parametrize('error', [PermissionError, OSError])
def test_disk_failure_blocks_back_then_flushes(tmp_path, monkeypatch, error):
    store = LocalStore(tmp_path)
    key = notebook.key_for(doc())
    store.save_document(key, doc())
    page = Page()
    main(page, FixtureClient, store)
    find(page, ft.TextButton, text='离线打开本地资料').on_click(None)
    find(page, ft.TextButton, text='打开本地笔记').on_click(None)
    field = find(page, ft.TextField, label='解答笔记（Markdown）')
    field.value = 'changed'
    field.on_change(None)
    with monkeypatch.context() as patch:
        def fail(*args):
            raise error('synthetic disk failure')
        patch.setattr(store, '_commit', fail)
        page.on_view_pop()
        assert '保存失败' in page_texts(page)
        assert LocalStore(tmp_path).get(key)['solutionMarkdown'] == 'first'
    page.on_app_lifecycle_state_change(SimpleNamespace(state=ft.AppLifecycleState.PAUSE))
    page.on_view_pop()
    assert page.views[-1].route == '/library'
    assert LocalStore(tmp_path).get(key)['solutionMarkdown'] == 'changed'


def test_library_flags_search_trash_and_export(tmp_path):
    store = LocalStore(tmp_path)
    d = doc('积分')
    key = notebook.key_for(d)
    store.save_document(key, d)
    docs = store.documents()
    assert docs[key]['updatedAt'] == d['updatedAt']
    for mode in ('收藏', '错题'):
        assert not notebook.query(docs, store, mode=mode)
        store.set(mode + '.' + key, True)
        assert notebook.query(docs, store, '积分', mode)
    assert notebook.query(docs, store, '物理', '按课程')
    assert '积分' in notebook.markdown(d).decode()
    store.set('trash.' + key, True)
    assert not notebook.query(docs, store) and notebook.query(docs, store, mode='回收站')
    assert not json.loads(store.export_backup())['documents']
    store.set('trash.' + key, False)
    assert json.loads(store.export_backup())['documents'][key] == d


def test_wrong_machine_rejected_even_in_correct_abi_directory():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        for abi in ('arm64-v8a', 'x86_64'):
            for name in ('libflutter.so', 'libapp.so'):
                archive.writestr('lib/' + abi + '/' + name, b'\x7fELF\x02\x01' + bytes(12) + b'>\0')
    with zipfile.ZipFile(stream) as archive, pytest.raises(ValueError, match='ELF'):
        verify_native_libraries(archive)

def test_library_repaints_after_marking_and_safe_delete(tmp_path):
    store = LocalStore(tmp_path)
    key = notebook.key_for(doc())
    store.save_document(key, doc())
    page = Page()
    main(page, FixtureClient, store)
    find(page, ft.TextButton, text='离线打开本地资料').on_click(None)
    find(page, ft.TextButton, text='收藏').on_click(None)
    assert find(page, ft.TextButton, text='取消收藏')
    find(page, ft.TextButton, text='移入回收站').on_click(None)
    assert '打开本地笔记' not in page_texts(page)
    menu = find(page, ft.Dropdown)
    menu.value = '回收站'
    menu.on_select(SimpleNamespace(control=menu))
    find(page, ft.TextButton, text='恢复').on_click(None)
    assert store.get(key)['solutionMarkdown'] == 'first'
    assert not LocalStore(tmp_path).get('trash.' + key)


def test_long_idle_revalidates_without_clearing_visible_home(tmp_path, monkeypatch):
    from test_android_network import login
    class Client(FixtureClient):
        started = threading.Event()
        release = threading.Event()
        calls = 0

        def get_my_courses(self):
            Client.calls += 1
            if Client.calls > 1:
                self.started.set()
                self.release.wait(2)
            return super().get_my_courses()

    page = Page()
    main(page, Client, LocalStore(tmp_path))
    login(page)
    existing = page.views[-1]
    current = time.time()
    monkeypatch.setattr(time, 'time', lambda: current + 301)
    page.on_app_lifecycle_state_change(SimpleNamespace(state=ft.AppLifecycleState.RESUME))
    assert Client.started.wait(1)
    assert page.views[-1] is existing
    assert 'Synthetic assignment' in page_texts(page) and '历史缓存' in page_texts(page)
    Client.release.set()
    wait_for(lambda: '刷新作业状态' in page_texts(page))
    assert '平台数据' in page_texts(page) and page.views[-1] is existing
