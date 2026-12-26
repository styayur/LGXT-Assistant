"""Presentation-only controls. Navigation and session transitions stay in the app."""
import flet as ft

if __package__:
    from . import appearance as ui_style, deadlines, notebook
else:
    import appearance as ui_style
    import deadlines
    import notebook

ICONS = ft.Icons
FG, MUTED, PRIMARY = ui_style.INK, ui_style.MUTED, ui_style.PRIMARY
WARN, ERR = ui_style.WARNING, ui_style.ERROR


def dashboard_conclusion(result):
    """One conclusion line that the loaded data can actually support."""
    if result['failed']:
        return '已加载部分不完整，不能视为全部完成'
    if not result.get('course_total') and result.get('automatic'):
        return '平台确认课程列表为空。'
    if not result.get('scope_count'):
        return '尚未选择要统计的课程，可在右上角筛选中选择。'
    if not result['selected_count'] and result.get('inactive_count') == result.get('scope_count'):
        return '所选课程尚未激活，暂无可统计的作业。'
    if not result['total']:
        return '平台已确认，所选已激活课程暂无作业。'
    if not result['pending']:
        uncounted = (result.get('scope_count', 0) - result['selected_count']
                     - result.get('inactive_count', 0))
        if result.get('excluded_count') or uncounted:
            return '已加载作业均已完成，部分课程尚未统计。'
        return '当前所选课程的作业均已完成。'
    return ''


def pending_rows(result, open_task, ics_action):
    controls = []
    pending = result['pending']
    cached = result.get('cached', False)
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
            except (ValueError, TypeError, OverflowError):
                attempts = '剩余次数未知'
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
    return controls


def work_rows(works, cached, open_questions):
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
    return controls


def library_rows(page, store, documents, recovered, open_question_document, snack):
    controls = []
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

    limit = 40
    def more(_):
        nonlocal limit
        limit += 40
        populate(True)

    def populate(event=None):
        nonlocal limit
        if event is not True:
            limit = 40
        rows = notebook.query(documents, store, (search.value or '').strip(), mode.value)
        results.controls = [ui_style.heading(f'我的笔记 · {len(rows)}')]
        for key, doc in rows[:limit]:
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
        if len(rows) > limit:
            results.controls.append(ft.TextButton('显示更多笔记', on_click=more))
        if not rows:
            results.controls.append(ft.Text('尚无保存的资料' if not documents else '没有匹配的笔记', color=MUTED))
        if event is not None:
            page.update()
    search.on_change = mode.on_select = populate
    populate()
    if documents:
        controls.extend([search, mode])
    controls.append(results)
    return controls
