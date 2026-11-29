"""
One theme for the whole app: set once on the page instead of on every control.
"""

import flet as ft

SEED_COLOR = ft.Colors.DEEP_PURPLE
PERFECT_COLOR = ft.Colors.AMBER_600     # highlight for Perfect Swaps
WHATSAPP_GREEN = "#25D366"


def apply(page: ft.Page, dark: bool) -> None:
    page.theme = ft.Theme(color_scheme_seed=SEED_COLOR)
    page.dark_theme = ft.Theme(color_scheme_seed=SEED_COLOR)
    page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
