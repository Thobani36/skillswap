"""Login screen ( / )."""

import flet as ft

import auth
from auth import ValidationError
from storage import StorageError


def hero() -> ft.Container:
    """The purple banner with the logo and tagline (also used on Register)."""
    return ft.Container(
        content=ft.Column(
            [
                ft.Icon(ft.Icons.SWAP_HORIZONTAL_CIRCLE, size=64, color=ft.Colors.WHITE),
                ft.Text("SkillSwap", size=34, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text("Teach what you know. Learn what you don't.", size=15, color=ft.Colors.WHITE_70,
                        text_align=ft.TextAlign.CENTER),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=4,
        ),
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=[ft.Colors.DEEP_PURPLE_600, ft.Colors.INDIGO_400],
        ),
        padding=ft.Padding.symmetric(vertical=32, horizontal=20),
        border_radius=24,
        width=float("inf"),
    )


async def build(app) -> ft.View:
    last_name = await app.recall("last_name", "")

    name = ft.TextField(width=float("inf"), label="Your name", value=last_name, prefix_icon=ft.Icons.PERSON,
                        autofocus=not last_name, border_radius=12)
    pin = ft.TextField(width=float("inf"), label="4-digit PIN", password=True, can_reveal_password=True, max_length=4,
                       keyboard_type=ft.KeyboardType.NUMBER, prefix_icon=ft.Icons.LOCK,
                       autofocus=bool(last_name), border_radius=12)
    login_button = ft.FilledButton("Log in", icon=ft.Icons.LOGIN, height=48, width=float("inf"))

    def clear_error(e):
        if e.control.error:
            e.control.error = None
            e.control.update()

    async def do_login(e):
        name.error = pin.error = None
        login_button.disabled = True   # no double-submits while we check
        app.page.update()
        try:
            user = await app.run(auth.login, app.backend, name.value, pin.value)
        except ValidationError as err:
            name.error = err.errors.get("name")
            pin.error = err.errors.get("pin")
        except StorageError as err:
            app.toast(str(err), error=True)
        else:
            await app.sign_in(user)
            return
        login_button.disabled = False
        app.page.update()

    async def go_register(e):
        await app.go("/register")

    async def go_join(e):
        await app.go("/join")

    name.on_change = pin.on_change = clear_error
    pin.on_submit = name.on_submit = do_login
    login_button.on_click = do_login

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
        controls=[
            ft.Container(
                content=ft.Column(
                    [
                        hero(),
                        ft.Text("Welcome back 👋", size=20, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                        name,
                        pin,
                        login_button,
                        ft.TextButton("New here? Create your profile", icon=ft.Icons.PERSON_ADD, on_click=go_register),
                        ft.TextButton("Invite classmates (QR code)", icon=ft.Icons.QR_CODE_2, on_click=go_join),
                    ],
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                max_width=440,
                width=float("inf"),
                padding=16,
            )
        ],
    )
