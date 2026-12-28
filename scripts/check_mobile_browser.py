"""Capture actual Flet renderer with explicit synthetic platform data.

Start: python scripts/preview_mobile.py --fixture --port 8554
Run: python scripts/check_mobile_browser.py
These are browser renderer checks, not Android APK/device acceptance.
"""
import os
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright, expect
from browser_input_checks import focus_editor
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/screenshots'
OUT.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.getenv('FLET_TEST_BROWSER', 'chromium'), headless=True)
    page=browser.new_page(viewport={'width':390,'height':844})
    errors=[];page.on('pageerror',lambda e:errors.append((str(e),e.stack)))
    page.goto('http://127.0.0.1:8554')
    # Flutter exposes its own readiness signal before inserting the text editors.
    page.wait_for_selector('flt-semantics-placeholder', state='visible')
    page.locator('flt-semantics-placeholder').dispatch_event('click')
    expect(page.get_by_role('textbox')).to_have_count(2)
    expect(page.get_by_text('Fixture · 合成数据验收，未连接真实平台',exact=True)).to_be_visible()
    page.wait_for_timeout(500)  # Flutter route animation is outside DOM/CSS animations.
    page.screenshot(path=str(OUT/'android-3.6.0-login-fixture.png'))
    # Flutter editing expects keyboard events; DOM fill alone does not commit text.
    expect(focus_editor(page,0)).to_have_value('')
    page.keyboard.type('fixture-user',delay=25)
    expect(focus_editor(page,1)).to_have_value('')
    page.keyboard.type('fixture-password',delay=25)
    page.get_by_role('button',name='登录理工学堂',exact=True).click()
    expect(page.get_by_role('button',name='刷新作业状态',exact=True)).to_be_visible()
    page.wait_for_timeout(500)
    expect(page.get_by_text('1 项未完成',exact=True)).to_be_visible()
    expect(page.get_by_text('接下来要完成',exact=True)).to_be_visible()
    page.screenshot(path=str(OUT/'android-3.6.0-dashboard-fixture.png'))
    page.set_viewport_size({'width':360,'height':740})
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT/'android-3.6.0-360-fixture.png'))
    page.emulate_media(color_scheme='dark')
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT/'android-3.6.0-dark-fixture.png'))
    for variant in ('360', 'dark'):
        with Image.open(OUT/f'android-3.6.0-{variant}-fixture.png') as shot:
            # Empty canvas beside the list and the bottom navigation stay light.
            for point in ((6, 12), (6, 500), (6, 710)):
                assert min(shot.getpixel(point)[:3]) >= 220, (variant, point)
    page.emulate_media(color_scheme='light')
    page.set_viewport_size({'width':390,'height':844})
    for tab, button, name in [('本地资料', '导出备份', 'library'), ('设置', '退出登录并清除设备会话', 'settings')]:
        page.get_by_role('tab',name=tab,exact=True).click()
        expect(page.get_by_role('button',name=button,exact=True)).to_be_visible()
        page.mouse.move(0, 0)
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT/f'android-3.6.0-{name}-fixture.png'))
    page.get_by_role('tab',name='课程',exact=True).click()
    # The access badge is part of the row's merged accessible name, so match the course itself.
    expect(page.get_by_role('group',name='Synthetic physics course #1')).to_be_visible()
    page.mouse.move(0, 0)
    page.wait_for_timeout(700)
    page.screenshot(path=str(OUT/'android-3.6.0-courses-fixture.png'))
    page.get_by_role('button').first.click()
    page.get_by_role('button',name='查看题目',exact=True).click()
    expect(page.get_by_text('图片待加载',exact=True)).not_to_be_visible()
    page.get_by_role('button',name='查看原图 / 识别公式 / AI 分析',exact=True).click()
    expect(page.get_by_text('题目与解答',exact=True)).to_be_visible()
    page.wait_for_timeout(500)
    save = page.get_by_role('button', name='保存学习材料', exact=True)
    expect(save).to_be_in_viewport(ratio=1)
    page.mouse.move(340, 650)
    page.mouse.wheel(0, 360)
    page.wait_for_timeout(500)
    solution = page.get_by_role('textbox', name='解答笔记（Markdown）')
    solution.click()
    expect(solution).to_be_focused()
    # Flutter must attach the editing channel after semantics focus.
    page.wait_for_timeout(500)
    page.keyboard.type('F(x) = x^3 / 3', delay=25)
    expect(solution).to_have_value('F(x) = x^3 / 3')
    expect(page.get_by_text('有未保存的修改', exact=True)).to_be_visible()
    page.screenshot(path=str(OUT/'android-3.6.0-question-fixture.png'))
    page.set_viewport_size({'width':390,'height':480})
    page.wait_for_timeout(500)
    expect(save).to_be_in_viewport(ratio=1)
    expect(solution).to_be_in_viewport()
    page.screenshot(path=str(OUT/'android-3.6.0-keyboard-height-fixture.png'))
    page.set_viewport_size({'width':844,'height':390})
    page.wait_for_timeout(500)
    expect(save).to_be_in_viewport(ratio=1)
    page.screenshot(path=str(OUT/'android-3.6.0-landscape-fixture.png'))
    expect(page.get_by_text('已保存到本机')).to_be_visible()
    save.click()
    expect(page.get_by_text('已保存到本机')).to_be_visible()
    assert not errors,errors
    browser.close()
