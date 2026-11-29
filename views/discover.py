"""Discover screen ( /discover ): your matches, people you could help, search by skill."""

import flet as ft

import swaps
from matching import find_matches, matching_offers, people_to_help, search_people
from models import User
from storage import StorageError
from swaps import SwapError
from ui import widgets
from ui.theme import PERFECT_COLOR


def full_width(dropdown: ft.Dropdown) -> ft.Row:
    """Stretch a dropdown across the dialog. (width=inf would also make its open menu full-screen.)"""
    return ft.Row([dropdown])


def open_propose_dialog(app, them: User, teach_options: list[str], learn_options: list[str]) -> None:
    """Dialog: 'I'll teach you X if you teach me Y'."""
    offer = ft.Dropdown(label="You'll teach", value=teach_options[0], expand=True, border_radius=12,
                        options=[ft.DropdownOption(key=s, text=s) for s in teach_options])
    want = ft.Dropdown(label="You'll learn", value=learn_options[0], expand=True, border_radius=12,
                       options=[ft.DropdownOption(key=s, text=s) for s in learn_options])
    message = ft.TextField(width=float("inf"), label="Message (optional)", hint_text=f"Say hi to {them.first_name}",
                           max_length=200, multiline=True, max_lines=3, border_radius=12)
    error = ft.Text(color=ft.Colors.ERROR, visible=False)
    send = ft.FilledButton("Send request", icon=ft.Icons.SEND)

    async def do_send(e):
        send.disabled = True
        error.visible = False
        app.page.update()
        try:
            await app.run(swaps.propose, app.backend, app.user, them, offer.value, want.value, message.value)
        except (SwapError, StorageError) as err:
            error.value = str(err)
            error.visible = True
            send.disabled = False
            app.page.update()
            return
        app.close_dialog(dialog)
        app.toast(f"Swap request sent to {them.first_name}.")

    send.on_click = do_send
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Row([widgets.avatar(them, 36), ft.Text(f"Swap with {them.first_name}", expand=True)], spacing=10),
        content=ft.Column(
            [
                ft.Text("Propose a fair trade: one skill for another.", color=ft.Colors.ON_SURFACE_VARIANT),
                full_width(offer), full_width(want), message, error,
            ],
            tight=True, spacing=14, width=380,
        ),
        actions=[ft.TextButton("Cancel", on_click=lambda e: app.close_dialog(dialog)), send],
    )
    app.page.show_dialog(dialog)


NOTHING = "__nothing__"   # dropdown key for "nothing in return"


def open_help_dialog(app, them: User) -> None:
    """Dialog: 'I'll help you with X', for nothing or for one of their skills."""
    skill = ft.Dropdown(label="You'll help with", value=them.learn[0], expand=True, border_radius=12,
                        options=[ft.DropdownOption(key=s, text=s) for s in them.learn])
    in_return = ft.Dropdown(
        label="In return", value=NOTHING, expand=True, border_radius=12,
        options=[ft.DropdownOption(key=NOTHING, text="Nothing, just helping 💜")]
        + [ft.DropdownOption(key=s, text=f"{s} (they teach you)") for s in them.teach],
    )
    message = ft.TextField(width=float("inf"), label="Message (optional)", hint_text=f"Say hi to {them.first_name}",
                           max_length=200, multiline=True, max_lines=3, border_radius=12)
    error = ft.Text(color=ft.Colors.ERROR, visible=False)
    send = ft.FilledButton("Offer help", icon=ft.Icons.VOLUNTEER_ACTIVISM)

    async def do_send(e):
        send.disabled = True
        error.visible = False
        app.page.update()
        wanted_back = "" if in_return.value == NOTHING else in_return.value
        try:
            await app.run(swaps.offer_help, app.backend, app.user, them, skill.value, wanted_back, message.value)
        except (SwapError, StorageError) as err:
            error.value = str(err)
            error.visible = True
            send.disabled = False
            app.page.update()
            return
        app.close_dialog(dialog)
        app.toast(f"Help offer sent to {them.first_name} 💜")

    send.on_click = do_send
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Row([widgets.avatar(them, 36), ft.Text(f"Help {them.first_name} out", expand=True)], spacing=10),
        content=ft.Column(
            [
                ft.Text("It doesn't need to be on your profile. Ask for a skill back, or nothing at all.",
                        color=ft.Colors.ON_SURFACE_VARIANT),
                full_width(skill), full_width(in_return), message, error,
            ],
            tight=True, spacing=14, width=380,
        ),
        actions=[ft.TextButton("Cancel", on_click=lambda e: app.close_dialog(dialog)), send],
    )
    app.page.show_dialog(dialog)


def person_card(them: User, top: list[ft.Control], body: list[ft.Control], action: ft.Control,
                highlight: bool = False) -> ft.Container:
    return widgets.card(
        ft.Column(
            [
                ft.Row([widgets.avatar(them), ft.Column(top, spacing=2, expand=True)],
                       vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=12),
                *body,
                ft.Row([action], alignment=ft.MainAxisAlignment.END),
            ],
            spacing=12,
        ),
        highlight=highlight,
    )


def propose_button(app, them: User, teach_options: list[str], learn_options: list[str]) -> ft.Control:
    async def propose(e):
        open_propose_dialog(app, them, teach_options, learn_options)

    return ft.FilledTonalButton("Propose swap", icon=ft.Icons.SWAP_HORIZ, on_click=propose)


def name_line(user: User, perfect: bool) -> ft.Row:
    controls = [ft.Text(user.name, weight=ft.FontWeight.BOLD, size=16)]
    if perfect:
        controls.append(widgets.perfect_badge())
    return ft.Row(controls, spacing=8, wrap=True)


def bio_text(user: User) -> ft.Text:
    return ft.Text(user.bio or "No bio yet.", size=13, color=ft.Colors.ON_SURFACE_VARIANT,
                   max_lines=2, overflow=ft.TextOverflow.ELLIPSIS)


def match_card(app, match) -> ft.Container:
    me, them = app.user, match.user
    body = []
    if match.they_teach_me:
        body.append(widgets.labelled_chips("Can teach you", match.they_teach_me, "match"))
    if match.i_teach_them:
        body.append(widgets.labelled_chips("Wants to learn from you", match.i_teach_them, "learn"))
    top = [name_line(them, match.is_perfect), bio_text(them)]
    action = propose_button(app, them, teach_options=match.i_teach_them or me.teach,
                            learn_options=match.they_teach_me or them.teach)
    card = person_card(them, top, body, action, highlight=match.is_perfect)
    # put the match % ring at the end of the first row
    card.content.controls[0].controls.append(widgets.match_ring(match.score))
    return card


def offer_help_button(app, them: User) -> ft.Control:
    async def offer(e):
        open_help_dialog(app, them)

    return ft.FilledTonalButton("Offer help", icon=ft.Icons.VOLUNTEER_ACTIVISM, on_click=offer)


def search_card(app, them: User, hits: list[str]) -> ft.Container:
    """A search result: shows what they teach and want, with every action that fits."""
    me = app.user
    i_teach = matching_offers(me.teach, them.learn)
    body = []
    if hits:
        body.append(widgets.labelled_chips("Teaches", hits, "match"))
    elif them.teach:
        body.append(widgets.labelled_chips("Can teach", them.teach, "teach"))
    if them.learn:
        body.append(widgets.labelled_chips("Wants to learn", them.learn, "learn"))

    actions = []
    if them.learn:
        actions.append(offer_help_button(app, them))
    if hits or them.teach:
        actions.append(propose_button(app, them, teach_options=i_teach or me.teach, learn_options=hits or them.teach))
    action = ft.Row(actions, alignment=ft.MainAxisAlignment.END, spacing=8)
    return person_card(them, [name_line(them, False), bio_text(them)], body, action)


def help_card(app, them: User) -> ft.Container:
    """Someone who wants to learn something: offer to help, whatever is on your profile."""
    body = [widgets.labelled_chips("Wants help with", them.learn, "learn")]
    if them.teach:
        body.append(widgets.labelled_chips("Could teach you back", them.teach, "teach"))
    return person_card(them, [name_line(them, False), bio_text(them)], body, offer_help_button(app, them))


async def build(app) -> ft.View:
    def load():
        return [User.from_dict(d) for d in app.backend.list("users")], swaps.load_swaps(app.backend)

    users, all_swaps = await app.run(load)
    me = next((u for u in users if u.id == app.user.id), None)
    if me is None:
        raise StorageError("Your profile couldn't be found. Please log out and log in again.")
    app.user = me
    matches = find_matches(me, users)
    perfect = [m for m in matches if m.is_perfect]
    others = [m for m in matches if not m.is_perfect]

    # "Lend a hand": random people who want to learn something. Skip people already shown
    # as matches, and never show someone I already have an open request with.
    matched_ids = {m.user.id for m in matches}
    open_ids = {s.partner_id(me.id) for s in all_swaps if s.involves(me.id) and s.status in swaps.OPEN_STATUSES}
    help_list = ft.Column(spacing=12)

    def deal_helpers():
        picked = people_to_help(me, users, skip_ids=matched_ids, never_ids=open_ids)
        help_list.controls = [help_card(app, u) for u in picked]

    def shuffle(e):
        deal_helpers()
        help_list.update()

    deal_helpers()
    help_section = ft.Column(
        [
            ft.Row(
                [
                    ft.Container(widgets.heading("💜 Lend a hand",
                                                 "Help with anything they want to learn, even if it's not on your "
                                                 "profile. Ask for a skill back, or nothing at all."),
                                 expand=True),
                    ft.IconButton(ft.Icons.SHUFFLE, tooltip="Show other people", on_click=shuffle),
                ],
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            help_list,
        ],
        spacing=12,
    )

    results = ft.Column(spacing=12)

    async def go_join(e):
        await app.go("/join")

    async def go_profile(e):
        await app.go("/profile")

    def show_matches():
        controls = []
        if perfect:
            controls.append(widgets.heading("Perfect Swaps", "You can teach each other. Start here!",
                                                icon=ft.Icons.SWAP_HORIZ, icon_color=PERFECT_COLOR))
            controls += [match_card(app, m) for m in perfect]
        if others:
            controls.append(widgets.heading("More matches", "One-way matches. Make them an offer anyway."))
            controls += [match_card(app, m) for m in others]
        if not matches:
            controls.append(widgets.empty_state(
                ft.Icons.SCHOOL, "No matches yet",
                "Add more skills to your profile, or invite classmates to join SkillSwap.",
                ft.Row([ft.FilledButton("Invite classmates", icon=ft.Icons.QR_CODE_2, on_click=go_join),
                        ft.OutlinedButton("Edit my skills", on_click=go_profile)],
                       alignment=ft.MainAxisAlignment.CENTER, wrap=True),
            ))
        if help_list.controls:
            controls.append(help_section)
        results.controls = controls

    def on_search(e):
        query = search.value.strip()
        if not query:
            show_matches()
        else:
            found = search_people(query, users, exclude_id=me.id)
            results.controls = [widgets.heading(f'Results for "{query}"',
                                                f"{len(found)} {'person' if len(found) == 1 else 'people'} found")]
            results.controls += [search_card(app, u, hits) for u, hits in found] or [
                widgets.empty_state(ft.Icons.SEARCH_OFF, "Nobody yet",
                                    "No classmate has that name, and nobody teaches that skill yet. "
                                    "Add it to the skills you want, and you'll get matched when someone joins.")
            ]
        results.update()

    search = ft.TextField(width=float("inf"), hint_text="Search classmates or skills, e.g. “Excel”", prefix_icon=ft.Icons.SEARCH,
                          border_radius=30, on_change=on_search)
    show_matches()

    header = ft.Column(
        [
            ft.Text(f"Hi {me.first_name}", size=26, weight=ft.FontWeight.BOLD),
            ft.Text(
                f"{len(matches)} {'person matches' if len(matches) == 1 else 'people match'} your skills"
                + (f" · {len(perfect)} perfect {'swap' if len(perfect) == 1 else 'swaps'}" if perfect else ""),
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
        ],
        spacing=2,
    )
    return widgets.main_view(app, "/discover", "SkillSwap", 0, [header, search, results])
