"""Browser renderer acceptance for the Focus release, using synthetic data only.

Start one server per scenario (each is an independent Flet session):
  python scripts/preview_mobile.py --fixture --focus --focus-mode pending   --headless --port 8561
  python scripts/preview_mobile.py --fixture --focus --focus-mode complete  --headless --port 8562
  python scripts/preview_mobile.py --fixture --focus --focus-mode network   --headless --port 8563
  python scripts/preview_mobile.py --fixture --focus --focus-mode pending --focus-insecure --headless --port 8564
Run one stage at a time, restarting that stage's server first, so a reused Flet session cannot
stall the next render:
  python scripts/check_mobile_focus.py home
  python scripts/check_mobile_focus.py scope
  python scripts/check_mobile_focus.py courses
  python scripts/check_mobile_focus.py complete
  python scripts/check_mobile_focus.py failure
  python scripts/check_mobile_focus.py settings
Run: python scripts/check_mobile_focus.py all
These are browser renderer checks, not Android APK or real-device acceptance.
"""
import sys
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from playwright.sync_api import TimeoutError as RenderTimeout

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.browser_input_checks import focus_editor  # noqa: E402
from scripts.synthetic_credentials import FIXTURE_PASSWORD, FIXTURE_USERNAME  # noqa: E402

OUT = ROOT / 'docs' / 'screenshots'
OUT.mkdir(parents=True, exist_ok=True)
PREFIX = 'android-3.6.0-focus'
PENDING, COMPLETE, FAILURE, INSECURE = 8561, 8562, 8563, 8564
STAGES = ('home', 'scope', 'courses', 'complete', 'partial', 'failure', 'settings')
LIVE = []

# Flet merges a row title and subtitle into the row button's accessible name, so state wording
# is matched against both the semantics labels and their text rather than one shape only.
READ_TREE = """() => {
  const parts = [];
  document.querySelectorAll('flt-semantics, flt-text').forEach((n) => {
    parts.push(n.getAttribute('aria-label') || '');
    parts.push((n.textContent || '').trim());
  });
  return parts.filter(Boolean).join('\\n');
}"""


def log(stage, message):
    print(f'[{stage}] {message}', flush=True)


def close_pages():
    """A driver that leaves a session open keeps the app's worker threads alive."""
    while LIVE:
        try:
            LIVE.pop().close()
        except Exception:
            pass


def open_app(browser, port, stage):
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.set_default_timeout(45000)
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.goto(f'http://127.0.0.1:{port}/')
    page.wait_for_selector('flt-semantics-placeholder', timeout=90000)
    page.locator('flt-semantics-placeholder').dispatch_event('click')
    page.wait_for_timeout(400)
    focus_editor(page, 0).click()
    page.keyboard.type(FIXTURE_USERNAME, delay=20)
    focus_editor(page, 1).click()
    page.keyboard.type(FIXTURE_PASSWORD, delay=20)
    page.get_by_role('button', name='登录理工学堂', exact=True).click()
    expect(page.get_by_role('button', name='刷新作业状态', exact=True)).to_be_visible(timeout=60000)
    page.wait_for_timeout(1200)
    log(stage, 'session ready')
    page._focus_errors = errors
    LIVE.append(page)
    return page


def rendered(page):
    return page.evaluate(READ_TREE)


def show(page, stage, *expected):
    """Wait until every phrase is present in the rendered semantics tree."""
    missing = list(expected)
    for _ in range(20):
        body = rendered(page)
        missing = [text for text in expected if text not in body]
        if not missing:
            return
        page.wait_for_timeout(1000)
    tree = rendered(page).replace('\n', ' | ')
    raise AssertionError(f'[{stage}] missing from render: {missing}\nrendered: {tree[:1200]}')


def hide(page, stage, *unexpected):
    body = rendered(page)
    found = [text for text in unexpected if text in body]
    assert not found, f'[{stage}] unexpectedly rendered: {found}'


def tap(page, locator):
    for attempt in (0, 1):
        try:
            locator.first.wait_for(state='attached', timeout=45000)
            locator.first.click(force=True, timeout=20000)
            return
        except RenderTimeout:
            if attempt:
                raise
            page.wait_for_timeout(1500)


def shot(page, stage, name):
    page.mouse.move(0, 0)
    page.wait_for_timeout(700)
    path = OUT / f'{PREFIX}-{name}-fixture.png'
    page.screenshot(path=str(path), timeout=45000)
    assert FIXTURE_PASSWORD not in page.evaluate('() => document.body.innerText'), \
        f'{name}: credential leaked into the render'
    assert not page._focus_errors, f'{name}: {page._focus_errors}'
    log(stage, f'screenshot {path.name}')


def tab(page, name):
    tap(page, page.get_by_role('tab', name=name, exact=True))
    page.wait_for_timeout(1500)


def stage_home(browser):
    page = open_app(browser, PENDING, 'home')
    show(page, 'home', '2 项未完成',
         '全部课程 · 其中 5 门已统计 · 作业 27/29 已完成',
         '2 门课程尚未激活，未计入统计。')
    hide(page, 'home', '重试 Zeta', '重试 Eta', 'HTTP 明文兼容')
    shot(page, 'home', 'home')


def stage_scope(browser):
    page = open_app(browser, PENDING, 'scope')
    tap(page, page.locator('flt-semantics[aria-label="选择统计的课程"]'))
    show(page, 'scope', '统计范围', '自动（推荐）', '手动选择要统计的课程')
    tap(page, page.get_by_role('radio', name='手动选择要统计的课程'))
    show(page, 'scope', 'Alpha', 'Zeta', 'Eta', '已激活 · 计入统计',
         '尚未激活 · 无法统计作业', '已选 5 / 7 门课程', '保存', '恢复自动')
    shot(page, 'scope', 'scope')
    tap(page, page.get_by_role('checkbox').nth(1))
    show(page, 'scope', '已选 4 / 7 门课程')
    tap(page, page.get_by_role('button', name='保存', exact=True))
    page.wait_for_timeout(2500)
    # Alpha is still counted and keeps two open assignments, so no completion claim may appear.
    show(page, 'scope', '已选 4 门课程 · 已加载作业 21/23 已完成', '2 项未完成')
    hide(page, 'scope', '当前所选课程的作业均已完成', '已加载作业均已完成')
    shot(page, 'scope', 'scope-saved')


def stage_courses(browser):
    page = open_app(browser, PENDING, 'courses')
    tab(page, '课程')
    show(page, 'courses', 'Alpha', 'Zeta', 'Eta', '未激活')
    shot(page, 'courses', 'courses')
    tap(page, page.locator('flt-semantics[role=group][aria-label*="Zeta"]'))
    show(page, 'courses', '重新检查激活状态', '尚未激活')
    hide(page, 'courses', '重试此课程')
    assert page.get_by_role('button', name='重试此课程').count() == 0
    shot(page, 'courses', 'inactive-detail')


def stage_complete(browser):
    page = open_app(browser, COMPLETE, 'complete')
    show(page, 'complete', '0 项未完成', '当前所选课程的作业均已完成。')
    assert '不能视为全部完成' not in rendered(page)
    shot(page, 'complete', 'complete')


def stage_failure(browser):
    page = open_app(browser, FAILURE, 'failure')
    show(page, 'failure', '1 门所选课程暂未加载，统计不完整，不能视为全部完成。')
    assert '当前所选课程的作业均已完成' not in rendered(page)
    tap(page, page.get_by_role('button', name='查看未加载的课程'))
    show(page, 'failure', 'Gamma：网络错误：连接失败或超时，请检查网络', '重试 Gamma')
    assert page.get_by_role('button', name='重试 Zeta').count() == 0
    shot(page, 'failure', 'failure')


def stage_settings(browser):
    page = open_app(browser, INSECURE, 'settings')
    hide(page, 'settings', 'HTTP 明文兼容')
    tab(page, '设置')
    show(page, 'settings', '会话已登录', '当前连接  HTTP 明文（未加密）',
         'HTTP 明文兼容：账号、密码、令牌和成绩可能被窃取或篡改。')
    assert 'HTTPS 已加密' not in rendered(page)
    shot(page, 'settings', 'settings')


def stage_partial(browser):
    """Every counted course is finished but the user hid one, so only a qualified claim is true."""
    page = open_app(browser, COMPLETE, 'partial')
    tap(page, page.locator('flt-semantics[aria-label="选择统计的课程"]'))
    show(page, 'partial', '统计范围', '手动选择要统计的课程')
    tap(page, page.get_by_role('radio', name='手动选择要统计的课程'))
    show(page, 'partial', '已选 5 / 7 门课程')
    tap(page, page.get_by_role('checkbox').nth(1))
    show(page, 'partial', '已选 4 / 7 门课程')
    tap(page, page.get_by_role('button', name='保存', exact=True))
    page.wait_for_timeout(2500)
    show(page, 'partial', '已选 4 门课程 · 已加载作业 23/23 已完成',
         '已加载作业均已完成，部分课程尚未统计。')
    hide(page, 'partial', '当前所选课程的作业均已完成')
    shot(page, 'partial', 'partial')


RUNNERS = {'home': stage_home, 'scope': stage_scope, 'courses': stage_courses,
           'complete': stage_complete, 'partial': stage_partial,
           'failure': stage_failure, 'settings': stage_settings}


def main():
    expect.set_options(timeout=45000)
    wanted = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if wanted != 'all' and wanted not in STAGES:
        raise SystemExit(f'unknown stage {wanted!r}; choose from {", ".join(STAGES)} or all')
    stages = STAGES if wanted == 'all' else (wanted,)
    with sync_playwright() as drive:
        browser = drive.chromium.launch(channel=os.getenv('FLET_TEST_BROWSER', 'chromium'), headless=True)
        try:
            for stage in stages:
                try:
                    RUNNERS[stage](browser)
                finally:
                    close_pages()
                log(stage, 'PASS')
        finally:
            close_pages()
            browser.close()
    print('Focus browser acceptance captured:',
          sorted(p.name for p in OUT.glob(f'{PREFIX}-*.png')), flush=True)


if __name__ == '__main__':
    main()
