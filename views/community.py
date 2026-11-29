"""Community screen ( /community ): what the class wants, can teach, and who swaps most."""

import flet as ft

import stats
import swaps
from models import User
from ui import widgets

MEDALS = ["🥇", "🥈", "🥉", "4.", "5."]


def stat_tile(value: int, label: str, icon) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [
                ft.Icon(icon, color=ft.Colors.PRIMARY),
                ft.Text(str(value), size=26, weight=ft.FontWeight.BOLD),
                ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2,
        ),
        bgcolor=ft.Colors.PRIMARY_CONTAINER,
        border_radius=16, padding=12, width=135,
    )


def wanted_row(stat, max_demand: int) -> ft.Column:
    tag = widgets.chip("Needs teachers!", "gap") if stat.needs_teachers else widgets.chip("Covered", "match")
    return ft.Column(
        [
            ft.Row([ft.Text(stat.skill, weight=ft.FontWeight.W_600, expand=True), tag]),
            ft.ProgressBar(value=stat.demand / max_demand, color=ft.Colors.PRIMARY,
                           bgcolor=ft.Colors.OUTLINE_VARIANT, border_radius=4, bar_height=8),
            ft.Text(f"{stat.demand} want to learn · {stat.supply} can teach", size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT),
        ],
        spacing=4,
    )


async def build(app) -> ft.View:
    def load():
        users = [User.from_dict(d) for d in app.backend.list("users")]
        all_swaps = swaps.load_swaps(app.backend)
        return users, all_swaps, stats.summary(users, all_swaps)

    users, all_swaps, summary = await app.run(load)
    wanted = stats.most_wanted(users)
    gaps = stats.skill_gaps(users)
    leaders = stats.leaderboard(users, all_swaps)

    async def go_profile(e):
        await app.go("/profile")

    tiles = ft.Row(
        [
            stat_tile(summary["members"], "members", ft.Icons.GROUPS),
            stat_tile(summary["skills"], "skills on offer", ft.Icons.LIGHTBULB),
            stat_tile(summary["perfect_pairs"], "perfect pairs", ft.Icons.AUTO_AWESOME),
            stat_tile(summary["completed"], "swaps completed", ft.Icons.EMOJI_EVENTS),
        ],
        wrap=True, spacing=10, run_spacing=10, alignment=ft.MainAxisAlignment.CENTER,
    )

    max_demand = max((s.demand for s in wanted), default=1)
    wanted_card = widgets.card(ft.Column(
        [widgets.heading("Most wanted skills", "What the class wants to learn, and whether anyone can teach it")]
        + ([wanted_row(s, max_demand) for s in wanted] or [ft.Text("No data yet.")]),
        spacing=14,
    ))

    controls = [widgets.heading("Your class at a glance", "Live from everyone's profiles"), tiles, wanted_card]

    if gaps:
        controls.append(widgets.card(ft.Column(
            [
                widgets.heading("Nobody teaches these yet", "People want them, but no one has offered. Could you?",
                                icon=ft.Icons.SEARCH_OFF),
                widgets.chips([f"{g.skill} · {g.demand} want" for g in gaps], "gap"),
                ft.Row([ft.TextButton("Add a skill to my profile", icon=ft.Icons.EDIT, on_click=go_profile)],
                       alignment=ft.MainAxisAlignment.END),
            ],
            spacing=10,
        )))

    leader_rows = [
        ft.Row(
            [
                ft.Text(MEDALS[i], size=20, width=32),
                widgets.avatar(user, 36),
                ft.Text(user.name + (" (you)" if user.id == app.user.id else ""), expand=True,
                        weight=ft.FontWeight.BOLD if user.id == app.user.id else None),
                ft.Text(f"{count} {'swap' if count == 1 else 'swaps'}", weight=ft.FontWeight.BOLD,
                        color=ft.Colors.PRIMARY),
            ],
            spacing=10,
        )
        for i, (user, count) in enumerate(leaders)
    ]
    controls.append(widgets.card(ft.Column(
        [widgets.heading("🏆 Top swappers", "Most completed swaps")]
        + (leader_rows or [ft.Text("Complete a swap to get on the board!", color=ft.Colors.ON_SURFACE_VARIANT)]),
        spacing=12,
    )))

    return widgets.main_view(app, "/community", "Community", 2, controls)
