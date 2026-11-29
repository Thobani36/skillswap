"""Requests screen ( /requests ): incoming, active, sent and past swaps."""

from datetime import datetime

import flet as ft

import swaps
from models import User
from storage import StorageError
from swaps import SwapError
from ui import widgets
from ui.theme import WHATSAPP_GREEN


def when(iso: str) -> str:
    """'2026-11-27T10:00:00' -> 'Yesterday' (or 'Today', '3 days ago', '12 Nov')."""
    try:
        moment = datetime.fromisoformat(iso)
    except ValueError:
        return ""
    days = (datetime.now().date() - moment.date()).days
    if days <= 0:
        return "Today"
    if days == 1:
        return "Yesterday"
    if days < 7:
        return f"{days} days ago"
    return moment.strftime("%d %b")


def deal_chips(swap, i_teach: str, i_learn: str) -> list[ft.Control]:
    """What each person gets out of it, e.g. 'You teach: Excel' + 'You learn: Python'."""
    result = []
    if i_teach:
        result.append(widgets.chip(f"You teach: {i_teach}", "teach"))
    if i_learn:
        result.append(widgets.chip(f"You learn: {i_learn}", "match"))
    if swap.is_free_help:
        result.append(widgets.chip("💜 Free help, nothing in return", "learn"))
    return result


def confirm(app, title: str, text: str, confirm_label: str, on_confirm, danger: bool = False) -> None:
    """A modal yes/no dialog for actions that matter."""
    async def yes(e):
        app.close_dialog(dialog)
        await on_confirm()

    style = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR) if danger else None
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text(title),
        content=ft.Text(text),
        actions=[
            ft.TextButton("Cancel", on_click=lambda e: app.close_dialog(dialog)),
            ft.FilledButton(confirm_label, on_click=yes, style=style),
        ],
    )
    app.page.show_dialog(dialog)


async def build(app) -> ft.View:
    def load():
        users = [User.from_dict(d) for d in app.backend.list("users")]
        return users, swaps.load_swaps(app.backend)

    users, all_swaps = await app.run(load)
    by_id = {u.id: u for u in users}
    me = app.user
    tabs = swaps.for_user(all_swaps, me.id)
    app.incoming_count = len(tabs["incoming"])   # keep the nav badge in sync

    body = ft.Column(spacing=12)

    async def act(func, *args, success: str, next_tab: str | None = None):
        try:
            await app.run(func, app.backend, *args)
        except (SwapError, StorageError) as err:
            app.toast(str(err), error=True)
            return
        app.toast(success)
        if next_tab:
            app.requests_tab = next_tab
        await app.refresh()

    def swap_card(swap) -> ft.Container:
        partner = by_id.get(swap.partner_id(me.id)) or User(name="Former member", id="?")
        i_teach, i_learn = swaps.roles(swap, me.id)
        controls = [
            ft.Row(
                [
                    widgets.avatar(partner),
                    ft.Column([ft.Text(partner.name, weight=ft.FontWeight.BOLD, size=16),
                               ft.Text(when(swap.created_at), size=12, color=ft.Colors.ON_SURFACE_VARIANT)],
                              spacing=2, expand=True),
                ],
                spacing=12,
            ),
            ft.Row(deal_chips(swap, i_teach, i_learn), wrap=True, spacing=6, run_spacing=6),
        ]
        if swap.message:
            controls.append(ft.Container(
                content=ft.Text(f"“{swap.message}”", italic=True, size=13),
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, padding=10, border_radius=10,
            ))

        actions: list[ft.Control] = []
        actions_alignment = ft.MainAxisAlignment.END
        if swap.status == "pending" and swap.to_id == me.id:
            async def accept(e, s=swap):
                await act(swaps.respond, s, me, True, success="Swap accepted! Say hi on WhatsApp 🎉", next_tab="active")

            async def decline(e, s=swap, p=partner):
                async def do():
                    await act(swaps.respond, s, me, False, success="Request declined.")
                confirm(app, "Decline this swap?", f"{p.first_name} won't be able to swap with you on this request.",
                        "Decline", do, danger=True)

            actions = [ft.OutlinedButton("Decline", icon=ft.Icons.CLOSE, on_click=decline),
                       ft.FilledButton("Accept", icon=ft.Icons.CHECK, on_click=accept)]

        elif swap.status == "pending":
            async def cancel(e, s=swap):
                async def do():
                    await act(swaps.cancel, s, me, success="Request cancelled.")
                confirm(app, "Cancel this request?", "It will be deleted.", "Cancel request", do, danger=True)

            # No expand=True here: inside a wrapping row it breaks the layout (huge grey box).
            actions = [ft.Text("Waiting for a reply…", italic=True, color=ft.Colors.ON_SURFACE_VARIANT),
                       ft.TextButton("Cancel request", on_click=cancel)]
            actions_alignment = ft.MainAxisAlignment.SPACE_BETWEEN

        elif swap.status == "accepted":
            # A real link (url=...): the phone opens WhatsApp straight from the tap. Awaiting
            # UrlLauncher.launch_url() instead could fail on Android Chrome and crash the session.
            link = swaps.whatsapp_link(partner.phone, swaps.whatsapp_message(me, partner, swap))

            async def complete(e, s=swap, p=partner):
                async def do():
                    await act(swaps.complete, s, me, success="Swap completed! 🏆 Nice work.", next_tab="history")
                confirm(app, "Mark as completed?", f"Only do this once you and {p.first_name} have both taught your skill.",
                        "Yes, we're done", do)

            actions = [ft.OutlinedButton("Mark complete", icon=ft.Icons.CHECK_CIRCLE, on_click=complete),
                       ft.Button("WhatsApp", icon=ft.Icons.CHAT, bgcolor=WHATSAPP_GREEN, color=ft.Colors.WHITE,
                                 url=ft.Url(link, target=ft.UrlTarget.BLANK))]

        else:
            done = swap.status == "completed"
            actions = [widgets.chip("✅ Completed" if done else "Declined", "match" if done else "gap")]

        controls.append(ft.Row(actions, alignment=actions_alignment, wrap=True, spacing=8,
                               vertical_alignment=ft.CrossAxisAlignment.CENTER))
        return widgets.card(ft.Column(controls, spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))

    empty = {
        "incoming": (ft.Icons.INBOX, "No requests yet", "When someone wants to swap with you, it shows up here."),
        "active": (ft.Icons.HANDSHAKE_OUTLINED, "No active swaps", "Accepted swaps appear here. Then chat on WhatsApp!"),
        "sent": (ft.Icons.SEND, "Nothing sent", "Find a match on Discover and propose a swap."),
        "history": (ft.Icons.HISTORY, "No history yet", "Completed and declined swaps end up here."),
    }

    def render():
        items = tabs[app.requests_tab]
        body.controls = [swap_card(s) for s in items] or [widgets.empty_state(*empty[app.requests_tab])]

    def on_tab(e):
        app.requests_tab = e.control.selected[0]
        render()
        body.update()

    def label(text, key):
        count = len(tabs[key])
        return f"{text} ({count})" if count else text

    segmented = ft.SegmentedButton(
        selected=[app.requests_tab],
        on_change=on_tab,
        show_selected_icon=False,      # saves space so all four tabs fit on a phone
        expand=True,
        segments=[
            ft.Segment(value="incoming", label=label("Inbox", "incoming")),
            ft.Segment(value="active", label=label("Active", "active")),
            ft.Segment(value="sent", label=label("Sent", "sent")),
            ft.Segment(value="history", label="Done"),
        ],
    )
    render()

    return widgets.main_view(app, "/requests", "Requests", 1, [
        widgets.heading("Your swaps", "Accept requests, chat on WhatsApp, then mark them complete."),
        ft.Row([segmented]),
        body,
    ])
