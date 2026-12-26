# -*- coding: utf-8 -*-
"""LGXT Assistant · Android (Flet)

移动端：
- SafeArea 顶栏：不遮挡系统状态栏/刘海，顶栏加高、触控友好
- 视图栈导航：手机返回键返回上一级菜单；在根级菜单双击返回才退出
- 与桌面版共用同一套 API 语义（相同 endpoint/参数与 (ok, data) 结构）
"""
import os
import inspect
import logging
import threading
import time

import flet as ft
import base64
import uuid
try:
    from .lgxt_transport import (
        APIClient as ApiClient, BASE_URL, DASHBOARD_DEADLINE_SECONDS, Deadline, INSECURE_WARNING, Outcome,
        TIMEOUT_MESSAGE,
    )
    from . import model_transport, question_documents, dashboard_scope, continuity, deadlines, notebook
    from .local_store import LocalStore
    from .session_state import SessionVault, encode_session, restore_session
    from .study_overview import (
        overview, classify_access, course_id, ACCESS_ACTIVE, ACCESS_INACTIVE, ACCESS_RESTRICTED,
        ACCESS_UNKNOWN,
    )
    from . import appearance as ui_style
except ImportError:
    from lgxt_transport import (
        APIClient as ApiClient, BASE_URL, DASHBOARD_DEADLINE_SECONDS, Deadline, INSECURE_WARNING, Outcome,
        TIMEOUT_MESSAGE,
    )
    import model_transport
    import question_documents
    import dashboard_scope, continuity, deadlines, notebook
    from local_store import LocalStore
    from session_state import SessionVault, encode_session, restore_session
    from study_overview import (
        overview, classify_access, course_id, ACCESS_ACTIVE, ACCESS_INACTIVE, ACCESS_RESTRICTED,
        ACCESS_UNKNOWN,
    )
    import appearance as ui_style

LOGIN_TIMEOUT = 20
APP_VERSION = '3.6.0'

ICONS = ft.Icons
BG = ui_style.PAPER
FG = ui_style.INK
MUTED = ui_style.MUTED
PRIMARY = ui_style.PRIMARY
WARN = ui_style.WARNING
ERR = ui_style.ERROR


def main(page, client_factory=ApiClient, storage=None, session_storage=None):
    local_store = storage if storage is not None else LocalStore()
    notes = local_store
    state_cache = local_store
    page.title = 'LGXT Assistant'
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ui_style.light_theme()
    page.padding = 0
    page.spacing = 0

    api = client_factory()
    vault = SessionVault(session_storage) if session_storage is not None else None
    if vault is None and storage is None:
        try:
            import flet_secure_storage as secure
            vault = SessionVault(secure.SecureStorage(
                android_options=secure.AndroidOptions(reset_on_error=False)))
        except ImportError:
            logging.warning('Device encrypted sessions unavailable; manual login remains available')
    state = {'username': '', 'courses': [], 'works': [],
             'questions': [], 'course': None, 'work': None}
    last_back = {'at': 0.0}
    workers = threading.local()
    state.update(owner='', snapshot=None, offline=False, editor=None, epoch=0, view_epoch=0, ai_cancel=None, ai_response=None, ai_pending=False,
                 scope=dashboard_scope.default(), access_by_course={}, works_by_course={}, overview=None)

    def session_task(action):
        if not vault:
            return
        async def run():
            try:
                await action()
            except Exception:
                logging.warning('Encrypted session storage unavailable')
                snack('设备加密存储不可用，请在下次启动时重新登录', WARN)
        page.run_task(run)

    def stop_ai(_=None):
        if state.get('ai_cancel'):
            state['ai_cancel'].set()
        response = state.get('ai_response')
        if response:
            threading.Thread(target=response.close, daemon=True).start()

    dash_lock = threading.Lock()
    view_lock = threading.RLock()

    def start_work(fn):
        epoch, view_epoch = state['epoch'], state['view_epoch']
        bound = api
        def guarded():
            workers.epoch, workers.view_epoch = epoch, view_epoch
            workers.client = bound
            if state['epoch'] != epoch:
                return
            fn()
        threading.Thread(target=guarded, daemon=True).start()

    def accepts_deadline(method):
        try:
            return 'deadline' in inspect.signature(method).parameters
        except (TypeError, ValueError):
            return False

    def call_bounded(method, *args, seconds=None, deadline=None):
        budget = deadline if deadline is not None else Deadline(seconds)
        if accepts_deadline(method):
            return method(*args, deadline=budget)
        return method(*args)

    def claim_dash(op):
        with dash_lock:
            if state.get('dash_op') != op:
                return False
            state['dash_op'] = None
            return True

    def leave_view():
        editor = state['editor']
        if editor and not editor.flush(close=True):
            return False
        state['editor'] = None
        stop_ai()
        state['view_epoch'] += 1
        return True

    def lifecycle(event):
        if event.state in (ft.AppLifecycleState.PAUSE, ft.AppLifecycleState.HIDE, ft.AppLifecycleState.DETACH):
            stop_ai()
            if state['editor']:
                state['editor'].flush()
    page.on_app_lifecycle_state_change = lifecycle

    def snack(msg, color=PRIMARY):
        notice = ft.SnackBar(
            content=ft.Text(msg, color=BG), bgcolor=color, close_icon_color=BG,
            behavior=ft.SnackBarBehavior.FLOATING, show_close_icon=True)
        page.show_dialog(notice)
        page.update()

    def ui(fn, *args, **kwargs):
        """从后台线程安全更新 UI。

        Flet 允许从任意线程调用控件方法与 page.update()；
        注意：不能用 ui(同步函数)（Flet 断言只接受协程函数，
        会抛 AssertionError 并导致界面停在 CONNECTING）。
        """
        epoch = getattr(workers, 'epoch', state['epoch'])
        view_epoch = getattr(workers, 'view_epoch', state['view_epoch'])
        if epoch != state['epoch'] or view_epoch != state['view_epoch']:
            return
        workers.guard_epoch = epoch
        workers.guard_view = view_epoch
        try:
            fn(*args, **kwargs)
        except Exception as exc:      # 兜底：任何 UI 异常都不能让界面卡死
            logging.warning('Mobile UI update failed')
            try:
                page.update()
            except Exception:
                logging.warning('Mobile UI/storage operation unavailable')
        finally:
            workers.guard_epoch = None
            workers.guard_view = None

    def loading(text):
        return ft.Container(ft.Column([
            ft.ProgressRing(width=26, height=26, stroke_width=3, color=PRIMARY),
            ft.Text(text, color=MUTED, size=15)],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=16),
            padding=ft.Padding.only(top=40))

    def exit_app():
        if not leave_view():
            return
        for fn in ('window_destroy', 'window_close'):
            try:
                getattr(page, fn)()
                return
            except Exception:
                logging.info('Native window close method unavailable')
        os._exit(0)

    def pop_view(_e=None):
        """返回上一级菜单；根级菜单双击返回才退出。"""
        if len(page.views) > 1:
            library = page.views[-2].route == '/library'
            if not leave_view():
                return
            page.views.pop()
            if library:
                show_library(library_store is local_store)
                return
            page.update()
            return
        now = time.time()
        if now - last_back['at'] < 2.0:
            exit_app()
        else:
            last_back['at'] = now
            snack('再按一次返回退出应用', WARN)

    page.on_view_pop = pop_view

    def make_view(route, title, subtitle, controls, show_nav=False, show_back=False,
                  on_back=None, nav_index=0, footer=None):
        def back_click(_e=None):
            if on_back:
                on_back()
            else:
                pop_view()

        gutter = ui_style.GUTTER
        header = []
        if show_back:
            header.append(ft.IconButton(icon=ICONS.ARROW_BACK, icon_color=FG,
                                        icon_size=24, width=48, height=48,
                                        tooltip='返回', on_click=back_click))
        title_lines = [ft.Text(title, color=FG, size=22 if show_back else 28,
                               weight=ft.FontWeight.BOLD, max_lines=2,
                               overflow=ft.TextOverflow.ELLIPSIS)]
        if subtitle:
            title_lines.append(ft.Text(subtitle, color=MUTED, size=14))
        header.append(ft.Column(title_lines, spacing=3, expand=True))

        # The login introduction scrolls with the form when the keyboard opens.
        column_controls = []
        if title:
            column_controls.append(ft.Container(
                ft.Row(header, spacing=3), padding=ft.Padding.only(
                    left=5 if show_back else gutter, right=gutter,
                    top=10 if show_back else 20, bottom=12)))
        if getattr(api, 'fixture', False):
            column_controls.append(ft.Container(
                ft.Text('Fixture · 合成数据验收，未连接真实平台', color=WARN, size=13),
                padding=ft.Padding.symmetric(horizontal=gutter, vertical=6)))
        # The plaintext-HTTP notice lives on the login form, in settings and behind
        # the one-time consent; it is not a permanent part of every screen.
        column_controls.append(ft.Container(
            ft.Column(controls, scroll=ft.ScrollMode.AUTO, spacing=14, expand=True,
                      horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            expand=True, padding=ft.Padding.only(left=gutter, right=gutter, top=12, bottom=12)))
        if footer is not None:
            column_controls.append(ft.Container(
                footer, bgcolor=BG, padding=ft.Padding.symmetric(horizontal=gutter, vertical=8)))
        if show_nav:
            column_controls.append(ft.NavigationBar(
                selected_index=nav_index, bgcolor=BG, indicator_color=ui_style.TINT, elevation=0,
                destinations=[
                    ft.NavigationBarDestination(icon=ICONS.FACT_CHECK_OUTLINED,
                                                selected_icon=ICONS.FACT_CHECK_ROUNDED, label='待办'),
                    ft.NavigationBarDestination(icon=ICONS.SCHOOL_OUTLINED,
                                                selected_icon=ICONS.SCHOOL_ROUNDED, label='课程'),
                    ft.NavigationBarDestination(icon=ICONS.FOLDER_OUTLINED,
                                                selected_icon=ICONS.FOLDER_ROUNDED, label='本地资料'),
                    ft.NavigationBarDestination(icon=ICONS.SETTINGS_OUTLINED,
                                                selected_icon=ICONS.SETTINGS_ROUNDED, label='设置'),
                ], on_change=lambda e: switch_tab(int(e.control.selected_index))))

        body = ft.Column(column_controls, spacing=0, expand=True,
                         horizontal_alignment=ft.CrossAxisAlignment.STRETCH, max_width=680)
        canvas = ft.Container(
            ft.SafeArea(content=body, expand=True), expand=True, alignment=ft.Alignment.TOP_CENTER,
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                                       colors=['#EBF4ED', BG], stops=[0, .36]))
        return ft.View(route=route, controls=[canvas], padding=0, bgcolor=BG)

    def show(view):
        """根级切换：清空视图栈，仅保留当前根视图。"""
        with view_lock:
            if _background_stale():
                return
            if not leave_view():
                return
            page.views.clear()
            page.views.append(view)
            page.update()

    def push(view):
        """进入下一级：压栈，手机返回键可回到上一级。"""
        with view_lock:
            if _background_stale():
                return
            if not leave_view():
                return
            # Loading and loaded controls describe the same screen, not two back steps.
            if page.views and page.views[-1].route == view.route:
                page.views.pop()
            page.views.append(view)
            page.update()

    def _background_stale():
        guard_epoch = getattr(workers, 'guard_epoch', None)
        guard_view = getattr(workers, 'guard_view', None)
        if guard_epoch is not None and state['epoch'] != guard_epoch:
            return True
        if guard_view is not None and state['view_epoch'] != guard_view:
            return True
        return False

    def switch_tab(index):
        if index == 0:
            show_dashboard()
        elif index == 1:
            show_courses()
        elif index == 2:
            show_library()
        else:
            show_settings()

    def back_to(route):
        """返回到栈中最近的指定 route（不存在则回根菜单）。"""
        for i in range(len(page.views) - 1, -1, -1):
            if page.views[i].route == route:
                if not leave_view():
                    return
                del page.views[i + 1:]
                page.update()
                return
        pop_view()

    # ---------------- 登录 ----------------
    user_field = ui_style.field('账号', prefix_icon=ICONS.PERSON_OUTLINE_ROUNDED,
                                autofill_hints=ft.AutofillHint.USERNAME,
                                text_input_action=ft.TextInputAction.NEXT)
    pass_field = ui_style.field('密码', prefix_icon=ICONS.LOCK_OUTLINE_ROUNDED,
                                password=True, can_reveal_password=True,
                                autofill_hints=ft.AutofillHint.PASSWORD,
                                enable_ime_personalized_learning=False,
                                autocorrect=False, enable_suggestions=False,
                                on_submit=lambda e: do_login())
    remember_session = ft.Checkbox(label='在此设备恢复会话（加密保存，不保存密码）', value=True,
                                   visible=vault is not None)
    def http_origin():
        from urllib.parse import urlsplit
        parts = urlsplit(getattr(api, 'base_url', BASE_URL))
        return f'{parts.scheme}://{parts.netloc}'

    def store_http_compat(enabled):
        try:
            if enabled:
                local_store.set('lgxt.http_compat', True)
                local_store.set('lgxt.http_origin', http_origin())
            else:
                local_store.remove('lgxt.http_compat')
                local_store.remove('lgxt.http_origin')
        except Exception:
            logging.warning('HTTP compatibility choice could not be stored')

    def stored_http_consent():
        """A remembered risk choice applies only to the origin and scheme it was given for."""
        try:
            if local_store.get('lgxt.http_compat') is not True:
                return False
            origin = local_store.get('lgxt.http_origin')
            if origin is None:
                local_store.set('lgxt.http_origin', http_origin())
                return True
            return origin == http_origin()
        except Exception:
            logging.warning('Stored HTTP compatibility choice unavailable')
            return False

    def http_compat_changed(_e=None):
        allowed = bool(insecure_opt.value)
        already = stored_http_consent()
        store_http_compat(allowed)
        if getattr(api, 'insecure', False):
            api.allow_insecure = allowed
        if allowed and not already:
            snack('已允许明文 HTTP：账号、密码与成绩将未加密传输', WARN)

    insecure_opt = ft.Checkbox(label='理解风险，允许明文 HTTP', value=False,
                               visible=api.insecure, on_change=http_compat_changed)
    insecure_opt.value = stored_http_consent()

    def show_login(err=''):
        try:
            if not user_field.value:
                user_field.value = local_store.get('lgxt.user') or ''
            local_store.remove('lgxt.pass')
        except Exception:
            logging.warning('Local mobile storage unavailable')
        controls = [
            ft.Container(ui_style.brand(), padding=ft.Padding.only(top=16, bottom=12)),
            ft.Column([ft.Text('从当前作业开始', color=FG, size=29, weight=ft.FontWeight.BOLD),
                       ft.Text('登录后查看课程、截止日期与学习进度', color=MUTED, size=15)], spacing=6),
            ft.Container(ft.AutofillGroup(ft.Column(
                [user_field, pass_field], spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)),
                padding=ft.Padding.only(top=10)),
        ]
        if api.insecure:
            controls.append(ui_style.notice('平台 HTTPS 尚未验证。兼容模式会明文传输账号、密码和成绩。'))
        else:
            controls.append(ft.Row([ft.Icon(ICONS.VERIFIED_USER_OUTLINED, size=18, color=ui_style.SUCCESS),
                                    ft.Text('使用配置的平台安全连接', color=ui_style.SUCCESS, size=14, expand=True)]))
        controls.append(ft.Column([insecure_opt, remember_session], spacing=0))
        for message in (err, getattr(local_store, 'warning', '')):
            if message:
                controls.append(ui_style.notice(message, error=True))
        controls.extend([
            ft.Button('登录理工学堂', on_click=do_login, min_height=54),
            ft.TextButton('离线打开本地资料', icon=ICONS.FOLDER_OPEN_ROUNDED, min_height=48,
                          on_click=lambda e: (cancel_login(), show_library())),
        ])
        show(make_view('/login', '', '', controls))

    def do_login(_e=None):
        if state.get('login_pending'):
            return
        if not user_field.value or not pass_field.value:
            snack('请输入用户名和密码', WARN)
            return
        if getattr(api, 'insecure', False) and not insecure_opt.value:
            decision = {'choice': None, 'finished': False}
            decision_lock = threading.Lock()
            def choose_http(allowed):
                with decision_lock:
                    if decision['choice'] is not None or decision['finished']:
                        return
                    decision['choice'] = allowed
                # Close this consent dialog even if a Snackbar was opened above
                # it. Replacing the view before Flutter's dismissal races the
                # dialog route and can leave its input barrier on screen.
                dialog.open = False
                page.update(dialog)
            def http_dismissed(_e=None):
                with decision_lock:
                    if decision['finished']:
                        return
                    decision['finished'] = True
                    allowed = decision['choice'] is True
                if allowed:
                    insecure_opt.value = True
                    store_http_compat(True)
                    do_login()
                else:
                    show_login('已阻止明文 HTTP；未发送账号或密码')
            dialog = ft.AlertDialog(
                title=ft.Text('允许明文 HTTP'),
                on_dismiss=http_dismissed,
                content=ft.Text('当前平台地址为 HTTP，安全传输未验证。允许以明文发送账号、密码和成绩？'
                                '这不是安全传输。记住此选择，可在登录页或设置中撤销；不会保存密码。'),
                actions=[ft.TextButton('取消', on_click=lambda e: choose_http(False)),
                         ft.TextButton('允许并登录', on_click=lambda e: choose_http(True))])
            page.show_dialog(dialog)
            return
        api.allow_insecure = bool(insecure_opt.value)
        login_id = uuid.uuid4().hex
        state['login_id'] = login_id
        state['login_pending'] = True
        state['login_started'] = time.time()
        connecting = [
            loading('正在连接理工学堂…'),
            ft.Row([
                ft.Button('取消', bgcolor=ui_style.TINT, color=FG,
                                  on_click=lambda e: cancel_login()),
                ft.Button('重试', bgcolor=PRIMARY, color=BG,
                                  on_click=lambda e: cancel_login()),
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=12),
        ]
        show(make_view('/login', '登录', '', connecting))
        username = user_field.value.strip()
        password = pass_field.value
        pass_field.value = ''
        insecure_login = bool(insecure_opt.value)

        def work():
            nonlocal api
            candidate = None
            try:
                candidate = client_factory()
                candidate.allow_insecure = insecure_login
                ok, msg = candidate.login(username, password)
            except Exception:
                ok, msg = False, '登录失败，请检查网络与配置'
            if not state.get('login_pending') or state.get('login_id') != login_id:
                if candidate: candidate.logout()
                return                            # 用户已取消
            state['login_pending'] = False
            if ok:
                # Keep the session that actually logged in. Copying only the token
                # drops cookies set by the platform response.
                previous = api
                api = candidate
                threading.Thread(target=previous.logout, daemon=True).start()
                activate_account(username)
                if vault:
                    if remember_session.value:
                        try:
                            raw = encode_session(api, username)
                        except (ValueError, AttributeError):
                            raw = None
                        epoch = state['epoch']
                        async def persist():
                            if raw and epoch == state['epoch']:
                                await vault.save(raw)
                            if epoch != state['epoch']:
                                await vault.forget()
                        session_task(persist)
                    else:
                        session_task(vault.forget)
                try:
                    local_store.set('lgxt.user', username)
                    local_store.remove('lgxt.pass')
                    if insecure_login:
                        store_http_compat(True)
                except Exception:
                    logging.warning('Local mobile storage unavailable')
                ui(show_dashboard)
            else:
                if candidate:
                    candidate.logout()
                ui(show_login, msg)

        start_work(work)

        def watchdog():
            time.sleep(LOGIN_TIMEOUT)
            if state.get('login_pending') and state.get('login_id') == login_id:
                state['login_pending'] = False
                ui(show_login, f'登录超时（{LOGIN_TIMEOUT}s）：请检查网络或服务器状态后重试')

        threading.Thread(target=watchdog, daemon=True).start()

    def cancel_login():
        state['login_id'] = None
        state['login_pending'] = False
        show_login('已取消登录；重试时请重新输入密码')

    # ---------------- 仪表盘 ----------------
    def activate_account(username, offline=False):
        """The home-page choice and confirmed access states belong to one account only."""
        if state['username'] != username:
            state['sync_failed'] = False
            state.update(courses=[], works_by_course={}, access_by_course={}, overview=None, snapshot=None)
        nonlocal notes, state_cache
        owner = continuity.namespace(getattr(api, 'base_url', BASE_URL), username)
        state.update(username=username, owner=owner, offline=offline)
        state['scope'] = dashboard_scope.load(local_store, username)
        if isinstance(local_store, LocalStore):
            root = local_store.path.parent / 'accounts' / owner
            notes = LocalStore(root)
            state_cache = LocalStore(root / 'dashboard')
        data = state_cache.get('snapshot.' + owner)
        cached = continuity.restore(data, state['scope'])
        if cached:
            courses, result = cached
            state.update(snapshot=data, courses=courses, overview=result,
                         access_by_course=result['access'], works_by_course={})

    def display_snapshot(message='', busy=False):
        cached = continuity.restore(state.get('snapshot'), state['scope'])
        if cached:
            render_dashboard(cached[1], message=message, busy=busy)
            return True
        return False

    def claim_dashboard_build():
        """One dashboard build at a time; a superseded result may not repaint the page."""
        op = uuid.uuid4().hex
        with view_lock:
            epoch, view_epoch, bound = state['epoch'], state['view_epoch'], api
            state['dash_op'] = op
        token = getattr(bound, '_op', None)

        def commit(render):
            with view_lock:
                if (state['epoch'] != epoch or state['view_epoch'] != view_epoch
                        or state.get('dash_op') != op):
                    return False
                state['dash_op'] = None
                workers.guard_epoch = epoch
                workers.guard_view = state['view_epoch']
                try:
                    render()
                finally:
                    workers.guard_epoch = None
                    workers.guard_view = None
            return True

        def live():
            with view_lock:
                return (state['epoch'] == epoch and state['view_epoch'] == view_epoch
                        and state.get('dash_op') == op)

        return bound, epoch, view_epoch, token, commit, live

    def collect_overview(client, courses, deadline, *, probe, force=()):
        """Single statistics source: reuse what is known, request only what the scope needs."""
        cache = state.get('works_by_course') or {}
        known = state.get('access_by_course') or {}
        wanted = dashboard_scope.wanted_ids(state['scope'], courses)
        forced = {str(value) for value in force}
        session = {'invalid': False, 'message': ''}

        def load_works(course_id):
            key = str(course_id)
            if not probe and key not in forced:
                if known.get(key) == ACCESS_INACTIVE:
                    return Outcome(False, '该课程尚未激活', kind=ACCESS_INACTIVE)
                if course_id in cache:
                    return True, list(cache[course_id])
            if deadline.expired():
                return Outcome(False, TIMEOUT_MESSAGE, kind='timeout', retryable=True)
            loaded = call_bounded(client.get_course_works, course_id, deadline=deadline)
            if getattr(loaded, 'auth_invalid', False):
                session['invalid'] = True
                session['message'] = loaded[1] if isinstance(loaded[1], str) else ''
            if loaded[0] and not continuity.valid_list(loaded[1], 'workId'):
                return Outcome(False, '平台作业数据无法确认', kind='invalid', retryable=True)
            return loaded

        result = overview(courses, load_works, wanted)

        def publish():
            present = dashboard_scope.course_ids(courses)
            merged = {key: value for key, value in known.items() if key in present}
            merged.update(result['access'])
            state['courses'] = list(courses)
            state['works_by_course'] = result['works_by_course']
            state['access_by_course'] = merged
            state['overview'] = result
            state['sync_failed'] = False
            if probe or force:
                try:
                    data = continuity.snapshot(courses, result, state['snapshot'])
                    state['snapshot'] = data
                    state_cache.set('snapshot.' + state['owner'], data)
                except (ValueError, TypeError, OSError):
                    result['cache_error'] = True

        return result, publish, session

    def show_dashboard():
        if state['offline']:
            display_snapshot('会话尚未验证，网络恢复后可直接刷新')
            return
        if not display_snapshot(busy=True) and state.get('overview'):
            render_dashboard(dict(state['overview'], cached=True), busy=True)
        elif not state.get('overview'):
            show(make_view('/dashboard', '学习待办', '按截止时间排序',
                           [loading(f'正在读取作业 · {DASHBOARD_DEADLINE_SECONDS} 秒内结束')],
                           show_nav=True, nav_index=0))
        bound, epoch, view_epoch, token, commit_refresh, live = claim_dashboard_build()

        def watch():
            time.sleep(max(0.05, DASHBOARD_DEADLINE_SECONDS) + 0.25)
            if not live() or getattr(bound, '_op', None) != token:
                return
            try:
                bound.cancel()
            except Exception:
                logging.warning('Dashboard refresh cancellation failed')
            commit_refresh(lambda: render_refresh_failure(
                '刷新超过时间上限，已停止等待。', list(state.get('courses') or [])))

        threading.Thread(target=watch, daemon=True).start()

        def work():
            client = getattr(workers, 'client', bound)
            deadline = Deadline(DASHBOARD_DEADLINE_SECONDS)
            try:
                if hasattr(client, 'invalidate_lists'):
                    client.invalidate_lists()
                courses_result = call_bounded(client.get_my_courses, deadline=deadline)
            except Exception:
                courses_result = False, '课程列表暂时不可用'
            if state['epoch'] != epoch or state['view_epoch'] != view_epoch:
                return
            if not courses_result[0] or not continuity.valid_list(courses_result[1], 'courseId'):
                if getattr(courses_result, 'auth_invalid', False):
                    commit_refresh(lambda: retire_session(courses_result[1] if isinstance(courses_result[1], str)
                                                          else '登录状态已失效，请重新登录'))
                else:
                    message = courses_result[1] if isinstance(courses_result[1], str) else '课程列表暂时不可用'
                    commit_refresh(lambda: render_refresh_failure(
                        message, list(state.get('courses') or [])))
                return
            result, publish, session = collect_overview(client, courses_result[1], deadline, probe=True)
            if session['invalid']:
                commit_refresh(lambda: retire_session(session['message'] or '登录状态已失效，请重新登录'))
                return
            commit_refresh(lambda: (publish(), render_dashboard(result)))

        start_work(work)

    def rebuild_dashboard(*, force=(), seconds=12):
        """Apply a scope choice from the cached course data without a full refresh."""
        if state['offline']:
            display_snapshot('会话尚未验证')
            return
        if not display_snapshot(busy=True):
            show(make_view('/dashboard', '学习待办', '按截止时间排序',
                           [loading('正在更新统计…')], show_nav=True, nav_index=0))
        bound, epoch, view_epoch, token, commit_refresh, live = claim_dashboard_build()

        def work():
            client = getattr(workers, 'client', bound)
            result, publish, session = collect_overview(
                client, list(state.get('courses') or []), Deadline(seconds), probe=False, force=force)
            if session['invalid']:
                commit_refresh(lambda: retire_session(session['message'] or '登录状态已失效，请重新登录'))
                return
            commit_refresh(lambda: (publish(), render_dashboard(result)))

        start_work(work)

    def retire_session(message='', forget=True):
        nonlocal api, notes, state_cache
        with view_lock:
            if getattr(workers, 'epoch', state['epoch']) != state['epoch']:
                return
            notes = state_cache = local_store
            state.update(owner='', snapshot=None, offline=False, login_id=None)
            ai_fields['key'].value = ''
            state['epoch'] += 1
            state['dash_op'] = None
            state['login_pending'] = False
            previous = api
            api = client_factory()
            state.update(username='', courses=[], works=[], questions=[], course=None, work=None,
                         works_by_course={}, access_by_course={}, overview=None,
                         scope=dashboard_scope.default())
            workers.guard_epoch = state['epoch']
            workers.guard_view = state['view_epoch']
            try:
                show_login(message)
            finally:
                workers.guard_epoch = None
                workers.guard_view = None
        if vault and forget:
            session_task(vault.forget)
        try:
            previous.cancel()
        except Exception:
            logging.warning('In-flight request cancellation failed')
        threading.Thread(target=previous.logout, daemon=True).start()

    def drop_rejected_session(message):
        retire_session(message or '登录状态已失效，请重新登录')

    def render_refresh_failure(message, stale_courses):
        state['sync_failed'] = True
        if display_snapshot('登录会话仍保留 · 上次加载的作业可能过期。' + message):
            return
        controls = [
            ft.Text('刷新没有完成', color=FG, size=24, weight=ft.FontWeight.BOLD),
            ft.Text(message, color=ERR, size=14),
            ft.Text('登录会话仍保留。网络或服务器异常不会清除有效登录。', color=MUTED, size=14),
            ft.Button('重试刷新', on_click=lambda e: show_dashboard(), min_height=48),
            ft.TextButton('离线打开本地资料', on_click=lambda e: show_library()),
        ]
        if stale_courses:
            controls.append(ft.Text(
                f'仍可查看上次加载的 {len(stale_courses)} 门课程，内容可能过期。', color=MUTED, size=14))
            controls.append(ft.OutlinedButton(
                '查看上次课程', on_click=lambda e: render_courses(stale_courses, '以下为上次成功加载的课程'),
                min_height=48))
        show(make_view('/dashboard', '学习待办', '网络恢复', controls, show_nav=True, nav_index=0))

    def retry_course(course_id):
        """Retry only a course that genuinely failed inside the statistics scope."""
        rebuild_dashboard(force=(course_id,), seconds=14)

    def dashboard_conclusion(result):
        """One conclusion line that the loaded data can actually support."""
        if result['failed']:
            return '已加载部分不完整，不能视为全部完成'
        if not result.get('scope_count'):
            return '尚未选择要统计的课程，可在右上角筛选中选择。'
        if not result['selected_count'] and result.get('inactive_count') == result.get('scope_count'):
            return '所选课程尚未激活，暂无可统计的作业。'
        if not result['total']:
            return '暂无作业，进入课程查看或稍后刷新'
        if not result['pending']:
            uncounted = (result.get('scope_count', 0) - result['selected_count']
                         - result.get('inactive_count', 0))
            if result.get('excluded_count') or uncounted:
                return '已加载作业均已完成，部分课程尚未统计。'
            return '当前所选课程的作业均已完成。'
        return ''

    def ics_action(pairs):
        owner = state['owner']
        async def export(_):
            if owner != state['owner']:
                return
            try:
                raw, skipped = deadlines.calendar(pairs, owner)
                await ft.FilePicker().save_file(file_name='LGXT-deadlines.ics', src_bytes=raw)
                if skipped:
                    snack(f'已跳过 {skipped} 项时间或编号未确认的作业', WARN)
            except ValueError as error:
                snack(str(error), WARN)
            except Exception:
                snack('日历文件未保存，请检查文件选择器', ERR)
        return export

    def refresh_action(_):
        if state['offline']:
            if not state.get('login_pending'):
                page.run_task(resume_saved_session)
        else:
            show_dashboard()

    def render_dashboard(result, message='', busy=False):
        pending, done, total = result['pending'], result['done'], result['total']
        failed = result.get('failed', 0)
        cached = result.get('cached', False)

        def open_task(course, work):
            state['course'] = course
            open_questions(work)

        summary = f'已加载作业完成 {done} 项，共 {total} 项'
        if failed:
            summary += f'；{failed} 门课程未加载，不能视为全部完成'
        scope_note = ('全部课程' if result.get('automatic', True)
                      else f"已选 {result.get('scope_count', 0)} 门课程")
        counted = result.get('selected_count', 0)
        detail = (f'{scope_note} · 已加载作业 {done}/{total} 已完成'
                  if counted == result.get('scope_count', counted)
                  else f'{scope_note} · 其中 {counted} 门已统计 · 作业 {done}/{total} 已完成')
        controls = [
            ft.Row([
                ft.Column([
                    ft.Text(f'{len(pending)} 项未完成', color=PRIMARY, size=34, weight=ft.FontWeight.BOLD),
                    ft.Text(detail, color=MUTED, size=14),
                ], spacing=4, expand=True),
                ft.IconButton(icon=ICONS.CALENDAR_MONTH_OUTLINED, icon_color=PRIMARY,
                              tooltip='导出所选课程待办 ICS', width=48, height=48,
                              on_click=ics_action(pending), visible=bool(pending)),
                ft.IconButton(icon=ICONS.FILTER_ALT_OUTLINED, icon_color=PRIMARY, icon_size=24,
                              width=48, height=48, tooltip='选择统计的课程',
                              on_click=lambda e: show_scope()),
            ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.ProgressBar(
                value=done / total if total else 0, bar_height=7, visible=bool(total) and not failed,
                color=PRIMARY, bgcolor=ui_style.TINT, border_radius=6,
                semantics_label=summary),
        ]
        if message:
            controls.append(ft.Text(message, color=WARN, size=14))
        if result.get('cache_error'):
            controls.append(ft.Text('本地快照写入失败，重启后可能显示上次数据', color=ERR))
        if result.get('inactive_count'):
            controls.append(ft.Row([
                ft.Icon(ICONS.LOCK_OUTLINE_ROUNDED, size=17, color=MUTED),
                ft.Text(f"{result['inactive_count']} 门课程尚未激活，未计入统计。",
                        color=MUTED, size=14, expand=True)], spacing=8))
        if failed:
            controls.append(ui_style.notice(
                f"{failed} 门所选课程暂未加载，统计不完整，不能视为全部完成。", error=True))
            details = []
            for failure in result.get('failures', []):
                label = failure.get('courseName') or str(failure.get('courseId'))
                row = [ft.Text(f"{label}：{failure.get('message', '加载失败')}", color=ERR, size=13)]
                row_cache = (state['snapshot'] or {}).get('rows', {}).get(str(failure['courseId']), {})
                if 'works' in row_cache:
                    def previous_works(_, course=failure):
                        state['course'] = course
                        cached_works(course)
                    row.append(ft.TextButton('查看历史作业', on_click=previous_works))
                if failure.get('retryable', True):
                    row.append(ft.OutlinedButton(
                        f"重试 {label}",
                        on_click=lambda e, cid=failure.get('courseId'): retry_course(cid),
                        min_height=48))
                details.append(ft.Column(row, spacing=6))
            controls.append(ft.ExpansionTile(
                title=ft.Text('查看未加载的课程', size=15),
                leading=ft.Icon(ICONS.ERROR_OUTLINE_ROUNDED, color=ERR),
                shape=ft.RoundedRectangleBorder(radius=16),
                collapsed_shape=ft.RoundedRectangleBorder(radius=16),
                collapsed_bgcolor=ui_style.FIELD, tile_padding=ft.Padding.symmetric(horizontal=12),
                controls=[ft.Column(details, spacing=12)]))
        controls.append(ui_style.heading('接下来要完成'))
        group = None
        now = deadlines.datetime.now(deadlines.CAMPUS)
        for course, work in pending:
            name, relative = deadlines.describe(work.get('expireTime'), now)
            if name != group:
                controls.append(ft.Text(name, color=WARN if name == '已逾期' else PRIMARY, size=14))
                group = name
            deadline = work.get('expireTime') or '平台未提供'
            attempts = '剩余次数未知'
            if work.get('tryTimes') is not None and work.get('times') is not None:
                try:
                    remaining = max(0, int(work['tryTimes']) - int(work['times']))
                    attempts = f'剩余 {remaining} 次' if remaining else '次数已用完，仍可查看题目'
                except (ValueError, TypeError):
                    pass
            controls.append(ft.ListTile(
                content_padding=ft.Padding.symmetric(vertical=4),
                leading=ui_style.symbol(ICONS.EVENT_NOTE_ROUNDED, color=ui_style.SUCCESS,
                                        fill='#DFF6F1', size=40),
                title=ft.Text(work.get('workName') or '未命名作业', size=17, weight=ft.FontWeight.W_600, color=FG),
                subtitle=ft.Text(f"{course.get('courseName', '')}\n截止：{deadline} · {relative}\n{attempts}", size=14, color=MUTED),
                is_three_line=True, min_height=90, horizontal_spacing=12,
                trailing=ft.IconButton(icon=ICONS.EVENT_OUTLINED, tooltip='导出此作业 ICS',
                                       on_click=ics_action([(course, work)])),
                on_click=lambda e, c=course, w=work: open_task(c, w)))
        if not pending:
            conclusion = ('缓存中无待办，当前平台状态未确认。' if cached else dashboard_conclusion(result))
            if conclusion:
                controls.append(ft.Text(conclusion, color=MUTED, size=16))
        if busy:
            controls.append(ft.Text('后台刷新中…', color=MUTED))
        else:
            controls.append(ft.OutlinedButton('重试刷新' if message else '刷新作业状态',
                            icon=ICONS.REFRESH_ROUNDED, on_click=refresh_action, min_height=48))
        subtitle = continuity.label(state.get('snapshot'), cached, failed)
        view = make_view('/dashboard', '学习待办', subtitle, controls, show_nav=True, nav_index=0)
        # Keep the mounted scrollable when revalidating the same dashboard.
        if page.views and page.views[-1].route == '/dashboard':
            current = page.views[-1].controls[0].content.content
            updated = view.controls[0].content.content
            current.controls[0] = updated.controls[0]
            current.controls[-2].content.controls = controls
            page.update()
        else:
            show(view)

    # ---------------- 统计范围 ----------------
    def show_scope():
        courses = list(state.get('courses') or [])
        if not courses:
            snack('课程列表尚未加载', WARN)
            return
        scope = dashboard_scope.normalize(state.get('scope'))
        access = state.get('access_by_course') or {}
        choice = {'mode': scope['mode'], 'selected': set(scope['selected'])}
        counter = ft.Text('', color=MUTED, size=14)

        def access_line(key):
            known = access.get(key) or ACCESS_UNKNOWN
            if known == ACCESS_ACTIVE:
                return '已激活 · 计入统计', ui_style.SUCCESS
            if known == ACCESS_INACTIVE:
                return '尚未激活 · 无法统计作业', MUTED
            if known == ACCESS_RESTRICTED:
                return '访问受限 · 本次未加载', WARN
            return '状态未确认 · 刷新后可判定', MUTED

        def counter_text():
            if choice['mode'] == 'auto':
                return '自动模式 · 已激活课程计入统计'
            return f"已选 {len(choice['selected'] & dashboard_scope.course_ids(courses))}" \
                   f" / {len(courses)} 门课程"

        radios = ft.RadioGroup(
            value=choice['mode'], on_change=lambda e: set_mode(e.control.value),
            content=ft.Column([
                ft.Radio(value='auto', label='自动（推荐）', active_color=PRIMARY),
                ft.Radio(value='manual', label='手动选择要统计的课程', active_color=PRIMARY)],
                spacing=2))
        rows = []
        for course in courses:
            key = course_id(course)
            text, color = access_line(key)
            box = ft.Checkbox(value=key in choice['selected'],
                              disabled=choice['mode'] != 'manual', active_color=PRIMARY,
                              on_change=lambda e, k=key: flip(e.control.value, k))
            rows.append((key, box, ft.ListTile(
                dense=True, toggle_inputs=True,
                content_padding=ft.Padding.symmetric(vertical=2, horizontal=4),
                leading=box,
                title=ft.Text(course.get('courseName') or f"课程 #{key}",
                              size=16, weight=ft.FontWeight.W_600, color=FG),
                subtitle=ft.Text(text, size=13, color=color))))
        counter.value = counter_text()

        def refresh():
            """Mutate the existing controls; rebuilding the view per tap loses scroll and focus."""
            counter.value = counter_text()
            radios.value = choice['mode']
            manual = choice['mode'] == 'manual'
            for key, box, _tile in rows:
                box.value = key in choice['selected']
                box.disabled = not manual
            page.update()

        def set_mode(value):
            if value == choice['mode']:
                return
            choice['mode'] = value
            if value == 'manual':
                choice['selected'] = set(
                    dashboard_scope.initial_selection(scope, courses, access))
            refresh()

        def flip(value, key):
            if choice['mode'] != 'manual':
                choice['mode'] = 'manual'
                choice['selected'] = set(
                    dashboard_scope.initial_selection(scope, courses, access))
            if value:
                choice['selected'].add(key)
            else:
                choice['selected'].discard(key)
            refresh()

        def restore_auto(_e=None):
            choice['mode'] = 'auto'
            refresh()

        def persist(_e=None):
            chosen = sorted(choice['selected'] & dashboard_scope.course_ids(courses))
            if not dashboard_scope.save(local_store, state['username'], choice['mode'], chosen):
                snack('统计范围未能保存', ERR)
                return
            state['scope'] = dashboard_scope.normalize(
                {'mode': choice['mode'], 'selected': chosen})
            snack('已更新首页统计范围')
            back_to('/dashboard')
            rebuild_dashboard()

        push(make_view(
            '/scope', '统计范围', '选择首页要计入的课程',
            [radios, *[tile for _key, _box, tile in rows],
             ft.Text('未激活的课程不会计入首页统计，也不会显示重试按钮。', color=MUTED, size=13)],
            show_back=True,
            footer=ft.Column([
                counter,
                ft.Row([ft.TextButton('恢复自动', min_height=44, on_click=restore_auto),
                        ft.Button('保存', min_height=44, on_click=persist)],
                       alignment=ft.MainAxisAlignment.END, spacing=6),
            ], spacing=2)))

    # ---------------- 课程 ----------------
    def show_courses():
        if state['offline'] or (state['snapshot'] and state.get('sync_failed')):
            render_courses(state['courses'], '历史缓存 · 当前状态未验证')
            return
        show(make_view('/courses', '课程', '选择课程查看作业',
                       [loading('正在加载课程…')], show_nav=True, nav_index=1))

        def work():
            result = call_bounded(workers.client.get_my_courses, seconds=12)
            if state['epoch'] != workers.epoch or state['view_epoch'] != workers.view_epoch:
                return
            if getattr(result, 'auth_invalid', False) and state['epoch'] == workers.epoch:
                retire_session(result[1] if isinstance(result[1], str) else '登录状态已失效，请重新登录')
                return
            if result[0] and continuity.valid_list(result[1], 'courseId'):
                ui(render_courses, result[1], '')
            else:
                message = result[1] if isinstance(result[1], str) else '课程列表暂时不可用'
                ui(render_courses, list(state.get('courses') or []), message)

        start_work(work)

    def access_badge(key):
        """One concise label per course; an unknown state is never labelled as a failure."""
        known = (state.get('access_by_course') or {}).get(key)
        if known == ACCESS_INACTIVE:
            return ui_style.pill('未激活', MUTED, ui_style.FIELD)
        if known == ACCESS_RESTRICTED:
            return ui_style.pill('访问受限', ui_style.WARNING, '#FFF6E6')
        if known == ACCESS_ACTIVE:
            return ui_style.pill('已激活', ui_style.SUCCESS, '#DFF6F1')
        return None

    def render_courses(courses, err):
        controls = []
        if err:
            controls.append(ft.Text(err, color=ERR, size=14))
        for course in courses:
            subtitle = ft.Text(f"#{course.get('courseId')}", color=MUTED, size=14)
            entry = ft.Container(
                ft.Row([
                    ui_style.symbol(ICONS.AUTO_STORIES_OUTLINED),
                    ft.Column([
                        ft.Text(course.get('courseName', ''), color=FG, size=17, weight=ft.FontWeight.W_600),
                        subtitle,
                    ], spacing=4, expand=True),
                    ft.IconButton(icon=ICONS.CHEVRON_RIGHT, icon_color=MUTED, width=48, height=48,
                                  on_click=lambda e, c=course: open_course_works(c)),
                ], spacing=12),
                padding=ft.Padding.symmetric(vertical=10), ink=True, border_radius=14,
                on_click=lambda e, c=course: open_course_works(c))
            badge = access_badge(course_id(course))
            if badge:
                entry.content.controls.insert(2, badge)
            controls.append(entry)
        if not courses and not err:
            controls.append(ft.Text('没有课程数据', color=MUTED, size=13))
        show(make_view('/courses', '课程', '选择课程查看作业', controls,
                       show_nav=True, nav_index=1))

    def cached_works(course):
        row = (state['snapshot'] or {}).get('rows', {}).get(course_id(course), {})
        if 'works' not in row:
            snack('此课程没有可用快照，请联网刷新', WARN)
            return
        render_works(row['works'], cached=True)

    def open_course_works(course):
        state['course'] = course
        if state['offline'] or state.get('sync_failed'):
            cached_works(course)
            return
        push(make_view('/works', course.get('courseName', ''), '作业列表',
                       [loading('正在加载作业…')], show_back=True,
                       on_back=lambda: back_to('/courses')))

        def work():
            client = getattr(workers, 'client', api)
            result = call_bounded(client.get_course_works, course['courseId'], seconds=12)
            if state['epoch'] != workers.epoch or state['view_epoch'] != workers.view_epoch:
                return
            if classify_access(result) == ACCESS_INACTIVE:
                state['access_by_course'] = {
                    **(state.get('access_by_course') or {}), course_id(course): ACCESS_INACTIVE}
                ui(render_works_inactive, result[1] if isinstance(result[1], str) else '', course)
                return
            if not result[0]:
                if getattr(result, 'auth_invalid', False):
                    retire_session(result[1] if isinstance(result[1], str) else '登录状态已失效，请重新登录')
                else:
                    row = (state['snapshot'] or {}).get('rows', {}).get(course_id(course), {})
                    if 'works' in row and classify_access(result) == ACCESS_UNKNOWN:
                        ui(cached_works, course)
                    else:
                        ui(render_works_error, result[1], course)
                return
            if not continuity.valid_list(result[1], 'workId'):
                ui(render_works_error, '作业数据未确认', course)
                return
            ui(render_works, result[1])

        start_work(work)

    def render_works_inactive(message, course):
        controls = [
            ui_style.pill('尚未激活', MUTED, ui_style.FIELD),
            ft.Text(message or '该平台提示此课程尚未绑定增值码。', color=FG, size=15),
            ft.Text('这是平台的业务状态，不是网络故障：此课程没有可统计的作业，'
                    '也不会出现在首页待办中。激活后重新检查即可恢复。', color=MUTED, size=14),
            ft.OutlinedButton('重新检查激活状态', icon=ICONS.REFRESH_ROUNDED, min_height=48,
                              on_click=lambda e: open_course_works(course)),
            ft.TextButton('返回课程列表', on_click=lambda e: back_to('/courses')),
        ]
        push(make_view('/works', course.get('courseName', ''), '作业列表', controls,
                       show_back=True, on_back=lambda: back_to('/courses')))

    def render_works_error(message, course):
        controls = [
            ft.Text(message, color=ERR, size=14),
            ft.Text('该课程加载失败。其他已加载课程仍然可用。', color=MUTED, size=14),
            ft.Button('重试此课程', on_click=lambda e: open_course_works(course), min_height=48),
        ]
        push(make_view('/works', course.get('courseName', ''), '作业列表', controls,
                       show_back=True, on_back=lambda: back_to('/courses')))

    def render_works(works, cached=False):
        controls = [ft.Text('历史缓存 · 当前状态未验证', color=WARN)] if cached else []
        if not works:
            controls.append(ft.Text('该课程暂无作业', color=MUTED, size=13))
        for work in works:
            grade = work.get('grade')
            try:
                remaining = max(0, int(work.get('tryTimes')) - int(work.get('times')))
            except (TypeError, ValueError, OverflowError):
                remaining = None
            if cached and grade is not None:
                status, color = '缓存中已完成', MUTED
            elif remaining is None:
                status, color = '提交次数未知', MUTED
            elif grade is not None:
                status, color = f'已完成 · {grade}', ui_style.SUCCESS
            elif remaining <= 0:
                status, color = '次数已用完', ERR
            elif remaining == 1:
                status, color = '最后一次', WARN
            else:
                status, color = f'剩余 {remaining}/{work.get("tryTimes", 0)} 次', PRIMARY
            controls.append(ft.Row([
                ft.Column([
                    ft.Text(work.get('workName') or '未命名作业', color=FG, size=17, weight=ft.FontWeight.W_600),
                    ft.Text(status, color=color, size=14, weight=ft.FontWeight.W_600),
                    ft.Text(f"截止：{work.get('expireTime') or '平台未提供'}", color=MUTED, size=14),
                ], spacing=5, expand=True),
                ft.Button('查看题目', bgcolor=ui_style.TINT, color=PRIMARY, min_height=48,
                          on_click=lambda e, w=work: open_questions(w)),
            ], spacing=12))
        push(make_view('/works', state['course'].get('courseName', ''),
                       '作业列表', controls, show_back=True,
                       on_back=lambda: back_to('/courses')))

    def open_questions(work):
        if state['offline']:
            snack('题目需联网验证会话，可从本地资料阅读已保存的笔记', WARN)
            return
        state['work'] = work
        return_route = page.views[-1].route if page.views else '/dashboard'
        push(make_view('/questions', work.get('workName', ''), '题目列表',
                       [loading('正在加载题目…')], show_back=True,
                       on_back=lambda: back_to(return_route)))

        def work_fn():
            outcome = workers.client.get_questions(work['workId'])
            if getattr(outcome, 'auth_invalid', False):
                ui(retire_session, '登录状态已失效，请重新登录')
                return
            ok, data = outcome
            if not ok:
                ui(snack, data, ERR)
                ui(back_to, return_route)
                return
            ui(render_questions, data)

        start_work(work_fn)

    def render_questions(questions):
        controls = [ft.Text(f'共 {len(questions)} 题', color=MUTED, size=14)]
        image_loaders = []
        for idx, q in enumerate(questions):
            image_holder = ft.Container(content=ft.Text('图片待加载', color=MUTED), on_click=lambda e, q=q: open_question_document(q))
            def fetch_image(q=q, holder=image_holder):
                try:
                    raw = workers.client.fetch_image(q.get('imgurl', ''))
                    encoded = base64.b64encode(raw).decode()
                    q['_image'] = 'data:' + question_documents.api.validate_image(raw) + ';base64,' + encoded
                    holder.content = ft.Image(src=base64.b64decode(encoded), height=200, fit=ft.BoxFit.CONTAIN)
                except Exception:
                    holder.content = ft.Text('图片不可用，点击查看题面与错误处理', color=ERR)
                ui(page.update)
            # Started after the new view is mounted, so navigation invalidation
            # does not invalidate the initial image request.
            image_loaders.append(fetch_image)
            controls.append(ft.Column([
                ft.Row([
                    ui_style.symbol(ICONS.ASSIGNMENT_OUTLINED, size=38),
                    ft.Column([
                        ft.Text(f"第 {idx + 1} 题 · {q.get('name') or '未命名'}",
                                color=FG, size=17, weight=ft.FontWeight.W_600),
                        ft.Text(f"ID {q.get('id', 'N/A')}", color=MUTED, size=13),
                    ], spacing=2, expand=True),
                ]),
                image_holder,
                ft.TextButton('查看原图 / 识别公式 / AI 分析', min_height=48,
                              on_click=lambda e, q=q: open_question_document(q)),
                ft.Text(f"答案：{q.get('answer', 'N/A')}", color=ui_style.SUCCESS, size=15),
            ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))

        grade_field = ui_style.field('成绩 0-100', value='100', width=138)

        submitting = threading.Event()
        confirmation_lock = threading.Lock()
        active_confirmation = {'id': None}
        work_id = state['work']['workId']
        def submit(_e):
            if submitting.is_set():
                snack('已有提交请求，请等待结果并核实', WARN); return
            value = (grade_field.value or '').strip()
            if not (value.isdigit() and 0 <= int(value) <= 100):
                snack('请输入 0-100 的成绩', WARN)
                return

            def work():
                try:
                    ok, msg = workers.client.submit_answer(work_id, value)
                    ui(snack, msg, WARN if '待核实' in msg else PRIMARY if ok else ERR)
                finally:
                    submitting.clear()

            def confirmed(_):
                with confirmation_lock:
                    if active_confirmation['id'] != confirmation_id or submitting.is_set(): return
                    active_confirmation['id'] = None
                    if (state['epoch'] != confirmation_epoch or state['view_epoch'] != confirmation_view
                            or time.monotonic() > confirmation_expires):
                        page.pop_dialog();snack('预览已失效，请重新预览提交', WARN); return
                    submitting.set()
                page.pop_dialog()
                start_work(work)
            def cancelled(_):
                with confirmation_lock:
                    if active_confirmation['id'] == confirmation_id:
                        active_confirmation['id'] = None
                page.pop_dialog()
            confirmation_epoch, confirmation_view = state['epoch'], state['view_epoch']
            confirmation_id = uuid.uuid4().hex
            confirmation_expires = time.monotonic() + 300
            with confirmation_lock:
                if submitting.is_set(): return
                active_confirmation['id'] = confirmation_id
            dialog = ft.AlertDialog(title=ft.Text('确认提交成绩'), content=ft.Text(f'本作业提交 {value} 分，会修改服务器记录并可能消耗提交次数。超时需到平台核实，不自动重试。'),
                                    actions=[ft.TextButton('取消', on_click=cancelled), ft.TextButton('确认提交', on_click=confirmed)])
            page.show_dialog(dialog)

        controls.append(ft.Row([grade_field,
                                ft.Button('提交成绩', min_height=52, on_click=submit)],
                               spacing=12, wrap=True))
        push(make_view('/questions', state['work'].get('workName', ''), '题目列表',
                       controls, show_back=True, on_back=lambda: back_to('/works')))
        for load_image in image_loaders:
            start_work(load_image)

    ai_fields = {
        'endpoint': ui_style.field('模型 HTTPS Endpoint（兼容接口）', value='https://api.openai.com/v1'),
        'model': ui_style.field('模型 ID'),
        'key': ui_style.field('API Key（仅本次会话）', password=True, can_reveal_password=True),
    }
    vision = ft.Checkbox(label='我已核实此模型支持图片', value=False)
    attach_image = ft.Checkbox(label='发送当前题目原图（可关闭，仅发送文字）', value=True)
    for field_name in ('endpoint', 'model'):
        ai_fields[field_name].on_change = lambda e: setattr(vision, 'value', False)

    async def export_backup(_=None):
        try:
            await ft.FilePicker().save_file(file_name='LGXT-study-notes.json', src_bytes=library_store.export_backup())
        except Exception:
            snack('备份未完成；请检查本地资料与文件选择器', ERR)

    async def import_backup(_=None):
        target, epoch = library_store, state['epoch']
        try:
            files = await ft.FilePicker().pick_files(allow_multiple=False, with_data=False)
            if not files: return
            file = files[0]
            if file.size > 32 * 1024 * 1024: raise ValueError('备份超过 32 MB')
            if not file.path: raise ValueError('请选择设备上的本地备份文件')
            from pathlib import Path
            with Path(file.path).open('rb') as source:
                raw = source.read(32 * 1024 * 1024 + 1)
            if len(raw)>32*1024*1024: raise ValueError('备份超过 32 MB')
            # A confirmation is necessary because matching document IDs replace
            # current content (the prior revision is retained atomically).
            confirmation_lock = threading.Lock()
            confirmation = {'chosen': False, 'restore': False, 'finished': False}
            def choose(restore):
                with confirmation_lock:
                    if confirmation['chosen'] or confirmation['finished']: return
                    confirmation['chosen'] = True
                    confirmation['restore'] = restore
                # Close this dialog, not whichever Snackbar is on the stack.
                # Wait for Flutter's dismissal before replacing the view or
                # opening a notice, which otherwise races the closing route.
                dialog.open = False
                page.update(dialog)
            def dismissed(_):
                with confirmation_lock:
                    if confirmation['finished']: return
                    confirmation['finished'] = True
                    restore = confirmation['restore']
                if not restore or state['epoch'] != epoch or target is not library_store: return
                try:
                    if target.drafts().documents():
                        raise ValueError('请先保存恢复的草稿')
                    count = target.import_backup(raw)
                    show_library(target is local_store);snack(f'已恢复 {count} 份资料，旧内容已保留为前一版本')
                except Exception:
                    snack('备份无效、版本未知或保存失败；原数据已保留', ERR)
            dialog = ft.AlertDialog(title=ft.Text('导入本地备份'), on_dismiss=dismissed,
                content=ft.Text('请核对来源和当前资料库。同编号笔记将替换，保留前一版本。请先保存草稿。'),
                actions=[ft.TextButton('取消', on_click=lambda e: choose(False)), ft.TextButton('确认导入', on_click=lambda e: choose(True))])
            page.show_dialog(dialog)
        except Exception:
            snack('备份未读取，请选择不超过 32 MB 的有效 JSON 备份', ERR)

    library_store = local_store

    def show_library(legacy=False):
        nonlocal library_store
        library_store = store = local_store if legacy else notes
        documents = store.documents() if hasattr(store, 'documents') else {}
        drafts = store.drafts() if hasattr(store, 'drafts') else None
        recovered = drafts.documents() if drafts else {}
        missing = recovered.keys() - documents.keys()
        documents.update({key: recovered[key] for key in missing})
        controls = [ft.Text(('旧版及未归属资料 · 与账号分开保存' if legacy or not state['owner'] else '当前账号 · 仅保存在本机')
                            + '。卸载前请导出备份。', size=14, color=MUTED)]
        for source in (store, drafts):
            if getattr(source, 'warning', ''):
                controls.append(ui_style.notice(source.warning, error=True))
        if recovered:
            controls.append(ft.Text('有未提交草稿，打开后请核对并保存，再备份或导入。', color=WARN))
        controls.append(ft.Row([
            ft.TextButton('导出备份', icon=ICONS.FILE_UPLOAD_OUTLINED, min_height=48, on_click=export_backup),
            ft.TextButton('导入备份 / 恢复', icon=ICONS.FILE_DOWNLOAD_OUTLINED, min_height=48, on_click=import_backup),
        ], wrap=True, spacing=4))
        if state['owner']:
            controls.append(ft.TextButton('返回账号资料' if legacy else '查看旧版及未归属资料',
                                          on_click=lambda e: show_library(not legacy)))
        search = ui_style.field('搜索课程、题目或笔记')
        mode = ft.Dropdown(value='最近编辑', options=[ft.DropdownOption(key=name) for name in
                           ('最近编辑', '最近学习', '按课程', '收藏', '错题', '回收站')])
        results = ft.Column(spacing=10)
        def toggle(key):
            try:
                store.set(key, not store.get(key))
                populate()
            except (ValueError, OSError):
                snack('资料状态未保存，请检查本地空间', ERR)

        def populate(event=None):
            rows = notebook.query(documents, store, (search.value or '').strip(), mode.value)
            results.controls = [ui_style.heading(f'我的笔记 · {len(rows)}')]
            for key, doc in rows:
                trashed = mode.value == '回收站'
                actions = []
                if not trashed:
                    actions.append(ft.TextButton('打开本地笔记', min_height=48,
                                   on_click=lambda e, d=doc: open_question_document(None, saved=d, store=store)))
                    for flag in ('收藏', '错题'):
                        item = flag + '.' + key
                        actions.append(ft.TextButton(('取消' if store.get(item) else '') + flag,
                                       on_click=lambda e, k=item: toggle(k)))
                if key not in recovered:
                    actions.append(ft.TextButton('恢复' if trashed else '移入回收站',
                                   on_click=lambda e, k='trash.' + key: toggle(k)))
                results.controls.extend([
                    ft.Text(('草稿 · ' if key in recovered else '') + (doc.get('title') or '本地题目'),
                            size=17, weight=ft.FontWeight.W_600, color=FG),
                    ft.Text(' · '.join(filter(None, (doc['courseName'], doc['workName'],
                                                    doc.get('updatedAt', '')[:10]))), size=14, color=MUTED),
                    ft.Row(actions, wrap=True, spacing=0)])
            if not rows:
                results.controls.append(ft.Text('尚无保存的资料' if not documents else '没有匹配的笔记', color=MUTED))
            if event is not None:
                page.update()
        search.on_change = mode.on_select = populate
        populate()
        if documents:
            controls.extend([search, mode])
        controls.append(results)
        if not state['username']:
            controls.append(ft.TextButton('返回登录', on_click=lambda e: show_login()))
        show(make_view('/library', '本地资料', '离线阅读 · 备份与恢复', controls, show_nav=bool(state['username']), nav_index=2))

    def open_question_document(q, saved=None, store=None):
        store = store or notes
        if saved:
            d = question_documents.validate_document(store.get(notebook.key_for(saved)) or saved)
            key = 'question.' + question_documents.document_key(d['courseId'], d['workId'], d['questionId'])
        else:
            key = 'question.' + question_documents.document_key(state['course']['courseId'], state['work']['workId'], q['id'])
            if store.get('trash.' + key):
                snack('笔记在回收站，请先恢复', WARN)
                return
            d = store.get(key) or {
            'schemaVersion': 1, 'courseId': str(state['course']['courseId']), 'workId': str(state['work']['workId']),
            'questionId': str(q['id']), 'title': q.get('name', ''), 'courseName': state['course']['courseName'],
            'workName': state['work']['workName'], 'sourceText': q.get('text', q.get('name', '')),
            'correctedMarkdown': '', 'solutionMarkdown': '', 'originalImage': q.get('_image', ''), 'sources': []}
        try:
            d = question_documents.validate_document(d)
        except ValueError:
            snack('本地题目无效，原数据已保留；请从本地资料导入有效备份', ERR)
            return
        corrected = ui_style.field('校正题面 / LaTeX 源码', value=d.get('correctedMarkdown', ''), multiline=True, min_lines=3, max_lines=8)
        solution = ui_style.field('解答笔记（Markdown）', value=d.get('solutionMarkdown', ''), multiline=True, min_lines=4, max_lines=10)
        question_input = ui_style.field('围绕此题追问', value='请逐步推导并说明公式适用条件', multiline=True)
        output = ft.Text('', selectable=True, color=FG)
        latex = ui_style.field('识别 LaTeX（机器生成，请核对后应用）', multiline=True, min_lines=2)
        cancel = threading.Event()
        save_status = ft.Text('编辑后请保存到本机', color=MUTED, size=13, expand=True)
        preview = ft.Text(corrected.value or '', selectable=True, color=FG)
        def report(message, status):
            save_status.value = message
            save_status.color = {'saved': ui_style.SUCCESS, 'error': ERR, 'dirty': WARN}.get(status, MUTED)
            page.update()

        def read():
            return dict(correctedMarkdown=corrected.value or '', solutionMarkdown=solution.value or '')

        try:
            editor = notebook.Editor(store, d, read, report)
        except (ValueError, OSError):
            snack('草稿损坏，已保留原文件。请检查存储或备份。', ERR)
            return
        if editor.dirty:
            corrected.value = preview.value = d['correctedMarkdown']
            solution.value = d['solutionMarkdown']
            save_status.value = '已恢复草稿 · 请核对后保存'
        else:
            save_status.value = '编辑后自动保存'
        try:
            store.set('read.' + key, time.time())
        except (ValueError, OSError):
            save_status.value = '存储暂不可写，请先检查空间与权限'

        def save(_=None):
            return editor.save()

        def edited(_):
            preview.value = corrected.value or ''
            editor.change()
        corrected.on_change = solution.on_change = edited

        def previous(_):
            try:
                old = question_documents.validate_document(store.get(key + '.previous'))
                if notebook.key_for(old) != key:
                    raise ValueError()
                corrected.value, solution.value = old['correctedMarkdown'], old['solutionMarkdown']
                edited(None)
            except ValueError:
                snack('前一版本不可用，当前内容已保留', WARN)

        async def export_markdown(_):
            try:
                raw = notebook.markdown(d | read())
                await ft.FilePicker().save_file(file_name='LGXT-note.md', src_bytes=raw)
            except Exception:
                snack('Markdown 导出未完成', ERR)

        def run_ai(recognize):
            if editor.closed:
                return
            if state.get('ai_pending'):
                snack('请先结束当前生成', WARN); return
            try:
                if not save(): return
                image = d.get('originalImage') if (recognize or attach_image.value) else None
                if recognize and not image:
                    raise ValueError('请等待原图加载，返回后重新打开此题')
                settings = {'provider':'OpenAI','endpoint':ai_fields['endpoint'].value,'model':ai_fields['model'].value,
                            'temperature':0.3,'maxTokens':4096,'visionEnabled':bool(vision.value)}
                prompt = ('Return only JSON with exactly two string fields text and latex. Recognize printed text and mathematical LaTeX, do not solve.' if recognize else question_input.value)
                messages = question_documents.context_messages(d, prompt, image)
                # Same provider-specific attachment serialization, with no secret persistence.
                content = messages[0]['content'] + '\n' + '\n'.join(a.get('text','') for a in messages[0]['attachments'])
                blocks = [{'type':'text','text':content}]
                if image: blocks.append({'type':'image_url','image_url':{'url':image}})
                prepared = [{'role':'user','content':blocks}]
                request_key = ai_fields['key'].value
                model_transport.request_config(settings, request_key, prepared)
            except Exception as exc:
                snack(str(exc), ERR); return
            state['ai_pending'] = True
            state['ai_cancel'] = cancel
            request_id = uuid.uuid4().hex
            state['ai_request_id'] = request_id
            cancel.clear()
            output.value = '正在生成；停止或离开页面将取消本地接收，不保证服务端停止计费。'
            page.update()
            def generate():
                text = ''
                try:
                    def response_ready(response):
                        state['ai_response'] = response
                        if cancel.is_set(): response.close()
                    for chunk in model_transport.stream(settings, request_key, prepared, cancel, response_ready):
                        text += chunk
                        if len(text) > 64000:
                            raise ValueError('输出超过限制')
                    if cancel.is_set(): return
                    if recognize:
                        parsed = question_documents.parse_recognition(text)
                        latex.value = parsed['latex']
                        output.value = parsed['text']
                    else:
                        output.value = text
                except Exception:
                    output.value = '模型请求失败或输出无效；已有文档已保留，请检查配置与能力。'
                finally:
                    if state.get('ai_request_id') == request_id:
                        state['ai_pending'] = False
                        state['ai_response'] = None
                    ui(page.update)
            start_work(generate)
        def apply_recognition(_):
            d['latex'] = latex.value or ''
            d['recognizedText'] = output.value
            corrected.value = output.value + '\n\n$$\n' + (latex.value or '') + '\n$$'
            edited(None)

        def append_reply(_):
            solution.value = (solution.value or '') + '\n' + output.value
            edited(None)

        controls = [ft.Text('来源：' + d['courseName'] + ' / ' + d['workName'], color=MUTED, size=14)]
        if d.get('originalImage'):
            image = ft.Image(src=base64.b64decode(d['originalImage'].split(',', 1)[1]), fit=ft.BoxFit.CONTAIN)
            controls.append(ft.Container(ft.InteractiveViewer(
                content=image, min_scale=0.5, max_scale=5), height=230))
        # Keep the preview plain text. Never interpret HTML or fetch Markdown URLs.
        controls.extend([
            corrected, ft.Text('校正预览 · LaTeX 源码', size=14, color=MUTED), preview, solution,
            ft.Row([ft.TextButton('导出 Markdown', on_click=export_markdown),
                    ft.TextButton('恢复前一版题面与解答', on_click=previous,
                                  visible=bool(store.get(key + '.previous')))], wrap=True),
            ui_style.heading('题目分析'),
            ui_style.notice('识别与解答可能有误。使用 AI 会将编辑内容和所选题图发送到配置的模型服务。'),
            ft.ExpansionTile(
                title=ft.Text('模型设置（密钥仅本次会话）', size=15),
                leading=ft.Icon(ICONS.TUNE_ROUNDED, color=PRIMARY),
                shape=ft.RoundedRectangleBorder(radius=16), collapsed_shape=ft.RoundedRectangleBorder(radius=16),
                collapsed_bgcolor=ui_style.FIELD, tile_padding=ft.Padding.symmetric(horizontal=12),
                controls=[ft.Column([*ai_fields.values(), vision, attach_image], spacing=12)]),
            question_input,
            ft.Button('使用 AI 分析此题', icon=ICONS.AUTO_AWESOME_OUTLINED, min_height=50,
                      on_click=lambda e: run_ai(False)),
            ft.Row([ft.TextButton('图片转 LaTeX', min_height=48, on_click=lambda e: run_ai(True)),
                    ft.TextButton('停止生成', min_height=48, on_click=stop_ai)], wrap=True),
            output, latex,
            ft.Row([ft.TextButton('应用校正结果到题面', min_height=48, on_click=apply_recognition),
                    ft.TextButton('将回复加入解答', min_height=48, on_click=append_reply)], wrap=True),
        ])
        save_bar = ft.Row([save_status, ft.Button('保存学习材料', min_height=50, on_click=save)], spacing=12)
        push(make_view('/question-document', '题目与解答', '', controls, show_back=True, footer=save_bar))
        state['editor'] = editor

    # ---------------- 设置 ----------------
    def show_settings():
        def logout(_e):
            stop_ai()
            ai_fields['key'].value = ''
            pass_field.value = ''
            retire_session('')
            try:
                local_store.remove('lgxt.pass')
            except Exception:
                logging.warning('Mobile UI/storage operation unavailable')

        secure = not api.insecure
        controls = [
            ui_style.brand(),
            ft.ExpansionTile(title=ft.Text(f'Android {APP_VERSION} Beta · Continuity'),
                leading=ft.Icon(ICONS.INFO_OUTLINE), controls=[
                    ft.Text('AGPL-3.0-only · Styayur · 本地格式 1'),
                    ft.Text('截止时间按 UTC+8 分组，未来三天为即将截止。日期不完整时不导出。'),
                    ft.Text(continuity.label(state.get('snapshot'), state['offline'],
                                             (state.get('overview') or {}).get('failed')))]),
            ui_style.heading('连接与会话'),
            ft.Row([
                ft.Icon(ICONS.SHIELD_OUTLINED, size=22, color=PRIMARY),
                ft.Text('会话尚未验证' if state['offline'] else '会话已登录' if state['username'] else '未登录', size=16, color=FG),
            ]),
            ft.Text(f'平台地址  {BASE_URL}', color=MUTED, size=14, selectable=True),
            ft.Row([
                ft.Icon(ICONS.LOCK_OUTLINE_ROUNDED if secure else ICONS.LOCK_OPEN_ROUNDED,
                        size=18, color=ui_style.SUCCESS if secure else ui_style.WARNING),
                ft.Text('当前连接  HTTPS 已加密' if secure else '当前连接  HTTP 明文（未加密）',
                        size=15, color=FG),
            ], spacing=8),
            (ft.Text('平台 HTTPS 尚未验证，本应用不会自动改用 HTTPS，也不会关闭证书校验。',
                     color=MUTED, size=14) if secure else ui_style.notice(INSECURE_WARNING, error=True)),
            ft.Text('风险确认只表示允许明文传输，不代表连接已加密。'
                    if not secure else '会话凭据保存在系统加密存储中，不写入明文配置或日志。',
                    color=MUTED, size=13),
            ft.Checkbox(label='理解风险，允许明文 HTTP', value=bool(insecure_opt.value), visible=api.insecure,
                        on_change=lambda e: (setattr(insecure_opt, 'value', bool(e.control.value)),
                                             http_compat_changed(), logout(e))),
            ft.Text('更改此选项后需要重新登录。', size=14, color=MUTED, visible=api.insecure),
            ui_style.heading('首页统计范围'),
            ft.Text(('自动模式：已激活的课程计入统计，未激活的课程自动排除。'
                     if state['scope'].get('mode') != 'manual' else
                     f"手动模式：已选择 {(state.get('overview') or {}).get('scope_count', 0)} 门课程。"),
                    color=MUTED, size=15),
            ft.Text('在首页待办卡片右上角的筛选图标中调整。', color=MUTED, size=13,
                    visible=bool(state['username'])),
            ui_style.heading('使用说明'),
            ft.Text('在课程中选择作业和题目，查看原图、校正公式或使用 AI 分析。'
                    '导出 Word 或 PDF 请使用桌面版。', color=MUTED, size=15),
            ft.Text('按返回键回到上一级。在首页连按两次退出。', color=MUTED, size=15),
            ft.Button('退出登录并清除设备会话', icon=ICONS.LOGOUT_ROUNDED,
                      bgcolor=ui_style.ERROR_TINT, color=ERR, min_height=52, on_click=logout),
        ]
        show(make_view('/settings', '设置', '', controls, show_nav=True, nav_index=3))

    # ---------------- 启动 ----------------
    show_login()
    if vault:
        async def resume_saved_session():
            import asyncio
            nonlocal api, notes, state_cache
            restore_id = uuid.uuid4().hex
            state.update(login_pending=True, login_id=restore_id)
            try:
                raw = await vault.load()
                if not raw:
                    if state['offline']:
                        retire_session('设备会话已清除，请重新登录', forget=False)
                    return
                if state.get('login_id') != restore_id:
                    return
                if api.insecure and not insecure_opt.value:
                    show_login('已有设备会话；请先允许当前 HTTP 兼容模式后重新登录')
                    return
                show(make_view('/login', '恢复会话', '正在向平台确认会话有效性', [
                    loading('正在验证会话…'),
                    ft.TextButton('取消并手动登录', on_click=lambda e: cancel_login()),
                    ft.TextButton('离线打开本地资料', on_click=lambda e: (cancel_login(), show_library())),
                ]))
                candidate = client_factory()
                candidate.allow_insecure = bool(insecure_opt.value)
                try:
                    username = restore_session(candidate, raw)
                except (ValueError, TypeError, KeyError):
                    await vault.forget()
                    candidate.logout()
                    retire_session('设备会话已过期或不适用于当前平台，请重新登录', forget=False)
                    return
                activate_account(username, offline=True)
                has_snapshot = display_snapshot('正在验证会话…', busy=True)
                ok, _ = await asyncio.to_thread(call_bounded, candidate.get_user_info, seconds=LOGIN_TIMEOUT)
                if state.get('login_id') != restore_id:
                    candidate.logout()
                    return
                on_home = page.views[-1].route in ('/login', '/dashboard')
                if ok:
                    previous, api = api, candidate
                    threading.Thread(target=previous.logout, daemon=True).start()
                    state['offline'] = False
                    if on_home:
                        show_dashboard()
                else:
                    rejected = getattr(candidate, 'authentication_rejected', False)
                    candidate.logout()
                    if rejected:
                        await vault.forget()
                        retire_session('登录状态已失效，请重新登录', forget=False)
                    elif has_snapshot:
                        if on_home:
                            display_snapshot('暂时无法联系平台 · 可离线浏览')
                    else:
                        notes = state_cache = local_store
                        state.update(username='', owner='', offline=False)
                        show_login('会话仍保留，但暂时无法联系平台。可稍后重试，或离线打开本地资料')
            except Exception:
                logging.warning('Device session could not be restored')
                if state.get('login_id') == restore_id:
                    if not state['offline'] or not display_snapshot('验证失败，登录状态未确认'):
                        retire_session('设备加密会话不可用，请重新登录', forget=False)
            finally:
                if state.get('login_id') == restore_id:
                    state['login_pending'] = False
        page.run_task(resume_saved_session)
    if storage is None:
        async def migrate_legacy_login():
            try:
                preferences = ft.SharedPreferences()
                username = await preferences.get('lgxt.user')
                await preferences.remove('lgxt.pass')
                if username and not local_store.get('lgxt.user'):
                    local_store.set('lgxt.user', str(username))
                    if not user_field.value:
                        user_field.value = str(username)
                        page.update()
            except Exception:
                logging.warning('Legacy preference cleanup unavailable; old passwords will never be read')
        page.run_task(migrate_legacy_login)


run = getattr(ft, 'run', None) or getattr(ft, 'app', None)
if __name__ == '__main__':
    run(main)
