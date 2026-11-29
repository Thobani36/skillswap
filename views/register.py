"""Create-profile screen ( /register )."""

import flet as ft

import auth
from auth import ValidationError
from models import split_skills
from storage import StorageError
from ui import widgets
from views.login import hero


def skill_field(label: str, hint: str, kind: str) -> tuple[ft.TextField, ft.Row]:
    """A comma-separated skills box with a live chip preview underneath."""
    preview = ft.Row(wrap=True, spacing=6, run_spacing=6)
    field = ft.TextField(width=float("inf"), label=label, hint_text=hint, helper="Separate skills with commas",
                         border_radius=12)

    def on_change(e):
        field.error = None
        preview.controls = [widgets.chip(s, kind) for s in split_skills(field.value)]
        app_page = e.control.page
        app_page.update()

    field.on_change = on_change
    return field, preview


async def build(app) -> ft.View:
    name = ft.TextField(width=float("inf"), label="Full name", prefix_icon=ft.Icons.PERSON, border_radius=12, autofocus=True)
    phone = ft.TextField(width=float("inf"), label="WhatsApp number", prefix_icon=ft.Icons.PHONE, border_radius=12,
                         keyboard_type=ft.KeyboardType.PHONE, helper="So swap partners can message you")
    pin = ft.TextField(width=float("inf"), label="Choose a 4-digit PIN", prefix_icon=ft.Icons.LOCK, password=True,
                       can_reveal_password=True, max_length=4, keyboard_type=ft.KeyboardType.NUMBER,
                       border_radius=12)
    bio = ft.TextField(width=float("inf"), label="Short bio (optional)", hint_text="e.g. Spreadsheet wizard, terrible cook",
                       max_length=auth.MAX_BIO_LENGTH, border_radius=12)
    teach, teach_preview = skill_field("Skills I can teach", "e.g. Excel, Public speaking, Guitar", "teach")
    learn, learn_preview = skill_field("Skills I want to learn", "e.g. Python, Photography", "learn")
    fields = {"name": name, "phone": phone, "pin": pin, "bio": bio, "teach": teach, "learn": learn}
    create_button = ft.FilledButton("Create my profile", icon=ft.Icons.ROCKET_LAUNCH, height=48, width=float("inf"))

    def clear_error(e):
        if e.control.error:
            e.control.error = None
            e.control.update()

    for field in (name, phone, pin, bio):
        field.on_change = clear_error

    async def create(e):
        for field in fields.values():
            field.error = None
        create_button.disabled = True
        app.page.update()
        try:
            user = await app.run(auth.register, app.backend, name.value, phone.value, pin.value,
                                 bio.value, teach.value, learn.value)
        except ValidationError as err:
            for key, message in err.errors.items():
                fields[key].error = message
        except StorageError as err:
            app.toast(str(err), error=True)
        else:
            app.toast(f"Welcome to SkillSwap, {user.first_name}! 🎉")
            await app.sign_in(user)
            return
        create_button.disabled = False
        app.page.update()

    async def back(e):
        await app.go("/")

    create_button.on_click = create
    learn.on_submit = create          # pressing Enter in the last field submits

    return ft.View(
        route="/register",
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Container(
                content=ft.Column(
                    [
                        ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back to login", on_click=back)]),
                        hero(),
                        widgets.heading("Create your profile", "Takes 30 seconds. Your skills are your currency."),
                        name, phone, pin, bio,
                        teach, teach_preview,
                        learn, learn_preview,
                        create_button,
                    ],
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                max_width=520,
                width=float("inf"),
                padding=16,
            )
        ],
    )
