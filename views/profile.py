"""Profile screen ( /profile ): edit your details and skills, dark mode, log out."""

import flet as ft

import auth
from auth import ValidationError
from storage import StorageError
from ui import widgets
from views.register import skill_field
from views.requests_view import confirm


async def build(app) -> ft.View:
    me = app.user
    dark_mode = app.page.theme_mode == ft.ThemeMode.DARK

    name = ft.TextField(width=float("inf"), label="Full name", value=me.name, prefix_icon=ft.Icons.PERSON,
                        border_radius=12)
    phone = ft.TextField(width=float("inf"), label="WhatsApp number", value=f"+{me.phone}",
                         prefix_icon=ft.Icons.PHONE, keyboard_type=ft.KeyboardType.PHONE, border_radius=12,
                         helper="Swap partners use this to message you")
    # The PIN is only needed when the name changes (the stored PIN hash includes the name).
    pin = ft.TextField(width=float("inf"), label="Your PIN", password=True, can_reveal_password=True, max_length=4,
                       keyboard_type=ft.KeyboardType.NUMBER, prefix_icon=ft.Icons.LOCK, border_radius=12,
                       helper="Enter your PIN to confirm your new name", visible=False)
    bio = ft.TextField(width=float("inf"), label="Bio", value=me.bio, max_length=auth.MAX_BIO_LENGTH, border_radius=12)
    teach, teach_preview = skill_field("Skills I can teach", "e.g. Excel, Guitar", "teach")
    learn, learn_preview = skill_field("Skills I want to learn", "e.g. Python", "learn")
    teach.value, learn.value = ", ".join(me.teach), ", ".join(me.learn)
    teach_preview.controls = [widgets.chip(s, "teach") for s in me.teach]
    learn_preview.controls = [widgets.chip(s, "learn") for s in me.learn]
    save_button = ft.FilledButton("Save changes", icon=ft.Icons.SAVE, height=46, width=float("inf"))
    fields = {"name": name, "phone": phone, "pin": pin, "bio": bio, "teach": teach, "learn": learn}

    def name_changed() -> bool:
        return auth.clean_name(name.value).lower() != me.name.lower()

    def on_name_change(e):
        name.error = None
        pin.visible = name_changed()
        app.page.update()

    def clear_error(e):
        if e.control.error:
            e.control.error = None
            e.control.update()

    name.on_change = on_name_change
    phone.on_change = pin.on_change = clear_error

    async def save(e):
        for field in fields.values():
            field.error = None
        save_button.disabled = True
        app.page.update()
        try:
            updated = await app.run(auth.update_profile, app.backend, me, bio.value, teach.value, learn.value,
                                    name=name.value, phone=phone.value, pin=pin.value)
        except ValidationError as err:
            for key, message in err.errors.items():
                fields[key].error = message
        except StorageError as err:
            app.toast(str(err), error=True)
        else:
            app.user = updated
            if updated.name != me.name:
                await app.remember("last_name", updated.name)   # pre-fills the login screen
                await app.save_login(updated)                   # a new name changes the saved login
            app.toast("Profile saved. Your matches are updated ✨")
            await app.refresh()                                 # redraw the header with the new details
            return
        save_button.disabled = False
        app.page.update()

    async def toggle_dark(e):
        await app.set_dark_mode(e.control.value)

    async def logout(e):
        confirm(app, "Log out?", "You can log back in with your name and PIN.", "Log out", app.sign_out)

    save_button.on_click = save

    header = widgets.card(ft.Row(
        [
            widgets.avatar(me, 64),
            ft.Column(
                [ft.Text(me.name, size=20, weight=ft.FontWeight.BOLD),
                 ft.Text(f"WhatsApp: +{me.phone}", color=ft.Colors.ON_SURFACE_VARIANT)],
                spacing=2, expand=True,
            ),
        ],
        spacing=16,
    ))

    settings = widgets.card(ft.Column(
        [
            ft.Row([ft.Icon(ft.Icons.DARK_MODE), ft.Text("Dark mode", expand=True),
                    ft.Switch(value=dark_mode, on_change=toggle_dark)]),
            ft.Divider(),
            ft.Row([ft.TextButton("Log out", icon=ft.Icons.LOGOUT, on_click=logout,
                                  style=ft.ButtonStyle(color=ft.Colors.ERROR))]),
        ],
        spacing=4,
    ))

    return widgets.main_view(app, "/profile", "Profile", 3, [
        header,
        widgets.heading("Your details", "The name and number your swap partners see."),
        name, phone, pin,
        widgets.heading("Your skills", "Change these any time. Matches update instantly."),
        bio, teach, teach_preview, learn, learn_preview,
        save_button,
        settings,
    ])
