"""Light Material 3 palette and reusable Android control styles."""
import flet as ft


PAPER = '#FFFFFF'
INK = '#182641'
MUTED = '#53647E'
PRIMARY = '#3155CA'
TINT = '#E5ECFF'
FIELD = '#F2F5FA'
SUCCESS = '#077467'
WARNING = '#905006'
ERROR = '#AD2934'
ERROR_TINT = '#FFF0EE'
GUTTER = 22


def light_theme():
    rounded = ft.RoundedRectangleBorder(radius=15)
    return ft.Theme(
        use_material3=True, color_scheme_seed=PRIMARY, scaffold_bgcolor=PAPER,
        color_scheme=ft.ColorScheme(
            primary=PRIMARY, on_primary=PAPER, primary_container=TINT,
            on_primary_container=PRIMARY, secondary_container=TINT,
            on_secondary_container=PRIMARY, surface=PAPER, on_surface=INK,
            surface_tint=ft.Colors.TRANSPARENT, on_surface_variant=MUTED,
            surface_container_low=FIELD, error=ERROR, error_container=ERROR_TINT,
            on_error_container=ERROR),
        system_overlay_style=ft.SystemOverlayStyle(
            status_bar_color=ft.Colors.TRANSPARENT, status_bar_icon_brightness=ft.Brightness.DARK,
            system_navigation_bar_color=PAPER, system_navigation_bar_icon_brightness=ft.Brightness.DARK),
        button_theme=ft.ButtonTheme(style=ft.ButtonStyle(
            shape=rounded, elevation=0, bgcolor=PRIMARY, color=PAPER,
            text_style=ft.TextStyle(size=16, weight=ft.FontWeight.W_600))),
        outlined_button_theme=ft.OutlinedButtonTheme(style=ft.ButtonStyle(
            shape=rounded, side=ft.BorderSide(0, ft.Colors.TRANSPARENT),
            bgcolor=TINT, color=PRIMARY)),
        text_button_theme=ft.TextButtonTheme(style=ft.ButtonStyle(
            color=PRIMARY, text_style=ft.TextStyle(size=15, weight=ft.FontWeight.W_600))),
        navigation_bar_theme=ft.NavigationBarTheme(
            height=72, elevation=0, bgcolor=PAPER, indicator_color=TINT,
            label_text_style=ft.TextStyle(size=12, weight=ft.FontWeight.W_600)),
    )


def field(label, **options):
    """Keep a visible focus cue without an idle outline."""
    return ft.TextField(
        label=label, text_size=16, color=INK, cursor_color=PRIMARY,
        filled=True, fill_color=FIELD, border_radius=16,
        border_color=ft.Colors.TRANSPARENT, border_width=1,
        focused_border_width=2, focused_border_color=PRIMARY,
        label_style=ft.TextStyle(color=MUTED, size=15),
        content_padding=ft.Padding.symmetric(horizontal=16, vertical=17),
        **options)


def symbol(icon, *, color=PRIMARY, fill=TINT, size=44):
    return ft.Container(
        ft.Icon(icon, color=color, size=size * .54),
        alignment=ft.Alignment.CENTER, width=size, height=size,
        bgcolor=fill, border_radius=size * .36)


def heading(title):
    return ft.Container(
        ft.Text(title, size=19, color=INK, weight=ft.FontWeight.BOLD),
        padding=ft.Padding.only(top=10, bottom=2))


def pill(text, color, fill):
    """A quiet state label; deliberately not a banner and not an error colour by default."""
    return ft.Container(
        ft.Text(text, size=12, color=color, weight=ft.FontWeight.W_600),
        padding=ft.Padding.symmetric(horizontal=9, vertical=4),
        bgcolor=fill, border_radius=999)


def notice(message, *, error=False):
    color = ERROR if error else WARNING
    return ft.Container(
        ft.Row([ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, size=19, color=color),
                ft.Text(message, expand=True, size=14, color=color)], spacing=10,
               vertical_alignment=ft.CrossAxisAlignment.START),
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        bgcolor=ERROR_TINT if error else '#FFF5E5', border_radius=14)


def brand():
    return ft.Row([
        ft.Container(
            ft.Icon(ft.Icons.AUTO_STORIES_ROUNDED, color=PAPER, size=26),
            width=46, height=46, border_radius=16, alignment=ft.Alignment.CENTER,
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=['#5985FF', '#354BD1'])),
        ft.Column([ft.Text('理工学堂助手', size=17, weight=ft.FontWeight.BOLD, color=INK),
                   ft.Text('LGXT Assistant', size=12, color=PRIMARY)], spacing=0, expand=True)
    ], spacing=12)
