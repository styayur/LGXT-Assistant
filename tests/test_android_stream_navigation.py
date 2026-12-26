"""Exercise leaving the editor with an in-flight synthetic response."""
import base64
import threading
from types import SimpleNamespace

import flet as ft
import pytest

from mobile.src import model_transport, notebook
from mobile.src.local_store import LocalStore
from mobile.src.main import main
from mobile.src.question_documents import validate_document
from test_mobile import FixtureClient, Page, find


@pytest.mark.parametrize('ocr', [False, True])
def test_return_while_receiving_model_output(tmp_path, monkeypatch, ocr):
    page, store = Page(), LocalStore(tmp_path)
    image = base64.b64encode(FixtureClient().fetch_image()).decode()
    doc = validate_document(dict(schemaVersion=1, courseId=1, workId=2, questionId=3,
                                 solutionMarkdown='before', originalImage='data:image/png;base64,' + image))
    key = notebook.key_for(doc)
    store.save_document(key, doc)
    started, closed, cancelled = threading.Event(), threading.Event(), threading.Event()

    def delayed(settings, request_key, prepared, cancel, response_ready):
        response_ready(SimpleNamespace(close=closed.set))
        started.set()
        if cancel.wait(3):
            cancelled.set()
        yield '{"text":"discard","latex":"discard"}'

    monkeypatch.setattr(model_transport, 'stream', delayed)
    main(page, FixtureClient, store)
    find(page, ft.TextButton, text='离线打开本地资料').on_click(None)
    find(page, ft.TextButton, text='打开本地笔记').on_click(None)
    find(page, ft.TextField, label='模型 ID').value = 'synthetic'
    find(page, ft.TextField, label='API Key（仅本次会话）').value = 'synthetic'
    find(page, ft.Checkbox, label='我已核实此模型支持图片').value = True
    if ocr:
        find(page, ft.TextButton, text='图片转 LaTeX').on_click(None)
    else:
        find(page, ft.Button, text='使用 AI 分析此题').on_click(None)
    assert started.wait(3)
    page.on_view_pop()
    assert cancelled.wait(3) and closed.wait(3)
    assert page.views[-1].route == '/library'
    assert LocalStore(tmp_path).get(key)['solutionMarkdown'] == 'before'
    assert 'discard' not in store.path.read_text(encoding='utf-8')
