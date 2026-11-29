"""
Reusable pieces of UI shared by several screens.
Colours come from the theme (PRIMARY, SURFACE...), so they work in light and dark mode.
"""

import flet as ft

from models import User
from ui.theme import PERFECT_COLOR

AVATAR_COLORS = [
    ft.Colors.DEEP_PURPLE_400, ft.Colors.TEAL_500, ft.Colors.PINK_400, ft.Colors.INDIGO_400,
    ft.Colors.ORANGE_600, ft.Colors.GREEN_600, ft.Colors.CYAN_700, ft.Colors.RED_400,
]

CHIP_COLORS = {
    "teach": (ft.Colors.PRIMARY_CONTAINER, ft.Colors.ON_PRIMARY_CONTAINER),
    "learn": (ft.Colors.SECONDARY_CONTAINER, ft.Colors.ON_SECONDARY_CONTAINER),
    "match": (ft.Colors.TERTIARY_CONTAINER, ft.Colors.ON_TERTIARY_CONTAINER),
    "gap": (ft.Colors.ERROR_CONTAINER, ft.Colors.ON_ERROR_CONTAINER),
}

NAV_ROUTES = ["/discover", "/requests", "/community", "/profile"]
MAX_CONTENT_WIDTH = 620


def avatar(user: User, size: int = 44) -> ft.CircleAvatar:
    color = AVATAR_COLORS[sum(map(ord, user.name)) % len(AVATAR_COLORS)]
    return ft.CircleAvatar(
        content=ft.Text(user.initials, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=size * 0.36),
        bgcolor=color,
        radius=size / 2,
    )


def chip(text: str, kind: str = "teach") -> ft.Container:
    bg, fg = CHIP_COLORS[kind]
    return ft.Container(
        content=ft.Text(text, size=12, color=fg, weight=ft.FontWeight.W_500),
        bgcolor=bg,
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        border_radius=20,
    )


def chips(skills: list[str], kind: str = "teach") -> ft.Row:
    return ft.Row([chip(s, kind) for s in skills], wrap=True, spacing=6, run_spacing=6)


def labelled_chips(label: str, skills: list[str], kind: str) -> ft.Column:
    return ft.Column(
        [ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT), chips(skills, kind)],
        spacing=4,
    )


def heading(text: str, subtitle: str | None = None, icon=None, icon_color=ft.Colors.PRIMARY) -> ft.Column:
    title = ft.Text(text, size=18, weight=ft.FontWeight.BOLD)
    if icon:
        title = ft.Row([ft.Icon(icon, size=22, color=icon_color), title], spacing=6,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER)
    controls = [title]
    if subtitle:
        controls.append(ft.Text(subtitle, size=13, color=ft.Colors.ON_SURFACE_VARIANT))
    return ft.Column(controls, spacing=2)


def card(content: ft.Control, highlight: bool = False) -> ft.Container:
    return ft.Container(
        content=content,
        padding=16,
        border_radius=16,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(2, PERFECT_COLOR) if highlight else ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
    )


def match_ring(score: int) -> ft.Stack:
    size = 54
    return ft.Stack(
        [
            ft.ProgressRing(value=score / 100, stroke_width=5, width=size, height=size,
                            color=ft.Colors.PRIMARY, bgcolor=ft.Colors.OUTLINE_VARIANT),
            ft.Container(
                content=ft.Text(f"{score}%", size=13, weight=ft.FontWeight.BOLD),
                alignment=ft.Alignment.CENTER, width=size, height=size,
            ),
        ],
        width=size, height=size,
    )


def perfect_badge() -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [ft.Icon(ft.Icons.SWAP_HORIZ, size=13, color=ft.Colors.BLACK),
             ft.Text("Perfect Swap", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.BLACK)],
            spacing=3, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=PERFECT_COLOR,
        padding=ft.Padding.symmetric(horizontal=8, vertical=3),
        border_radius=12,
    )


def empty_state(icon, title: str, subtitle: str, action: ft.Control | None = None) -> ft.Container:
    controls = [
        ft.Icon(icon, size=56, color=ft.Colors.OUTLINE),
        ft.Text(title, size=17, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
        ft.Text(subtitle, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
    ]
    if action:
        controls.append(action)
    return ft.Container(
        content=ft.Column(controls, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
        padding=ft.Padding.symmetric(vertical=40, horizontal=16),
        alignment=ft.Alignment.CENTER,
    )


def content(controls: list[ft.Control], spacing: int = 16) -> ft.Container:
    """Centre a screen's content and stop it getting too wide on big screens."""
    return ft.Container(
        content=ft.Column(controls, spacing=spacing, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
        max_width=MAX_CONTENT_WIDTH,
        width=float("inf"),
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
    )


def count_badge(count: int) -> ft.Badge | None:
    return ft.Badge(label=str(count)) if count else None


def nav_bar(app, selected: int) -> ft.NavigationBar:
    async def on_change(e):
        await app.go(NAV_ROUTES[e.control.selected_index])

    # The badge sits on the icon control, so the poller can update it live.
    # It's kept in `data`; main.py hands it to the App once this screen is actually shown.
    requests_icon = ft.Icon(ft.Icons.SWAP_HORIZ, badge=count_badge(app.incoming_count))
    return ft.NavigationBar(
        selected_index=selected,
        on_change=on_change,
        data=requests_icon,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.EXPLORE_OUTLINED, selected_icon=ft.Icons.EXPLORE, label="Discover"),
            ft.NavigationBarDestination(icon=requests_icon, label="Requests"),
            ft.NavigationBarDestination(icon=ft.Icons.GROUPS_OUTLINED, selected_icon=ft.Icons.GROUPS, label="Community"),
            ft.NavigationBarDestination(icon=ft.Icons.PERSON_OUTLINE, selected_icon=ft.Icons.PERSON, label="Profile"),
        ],
    )


def app_bar(app, title: str) -> ft.AppBar:
    async def refresh(e):
        await app.refresh()

    async def show_join(e):
        await app.go("/join")

    return ft.AppBar(
        title=ft.Row(
            [ft.Icon(ft.Icons.SWAP_HORIZONTAL_CIRCLE, color=ft.Colors.PRIMARY), ft.Text(title, weight=ft.FontWeight.BOLD)],
            spacing=8,
        ),
        automatically_imply_leading=False,
        actions=[
            ft.IconButton(ft.Icons.QR_CODE_2, tooltip="Invite classmates", on_click=show_join),
            ft.IconButton(ft.Icons.REFRESH, tooltip="Refresh", on_click=refresh),
        ],
    )


def main_view(app, route: str, title: str, selected: int, controls: list[ft.Control]) -> ft.View:
    """A logged-in screen: app bar + scrolling content + bottom navigation."""
    return ft.View(
        route=route,
        appbar=app_bar(app, title),
        navigation_bar=nav_bar(app, selected),
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        padding=0,
        controls=[content(controls)],
    )


def error_view(app, route: str, message: str) -> ft.View:
    async def retry(e):
        await app.refresh()

    return ft.View(
        route=route,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            empty_state(
                ft.Icons.CLOUD_OFF, "Something went wrong", message,
                ft.FilledButton("Try again", icon=ft.Icons.REFRESH, on_click=retry),
            )
        ],
    )
