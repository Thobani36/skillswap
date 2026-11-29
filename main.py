"""
SkillSwap: teach what you know, learn what you don't.

Run as a desktop app:   python main.py
Run for the whole class (phones join with the QR code):
    flet run --web --host "*" --port 8550 main.py
"""

import asyncio
import os
import traceback

import flet as ft

import config
from models import User
from seed_data import seed_demo_data
from storage import JsonBackend, StorageError, get_backend
from swaps import load_swaps
from app import App
from ui import theme, widgets
from views import community, discover, join, login, profile, register, requests_view

# One backend shared by every session (in web mode, every phone).
BACKEND = get_backend()
if isinstance(BACKEND, JsonBackend) and config.SEED_DEMO_DATA:
    try:
        seed_demo_data(BACKEND)
    except StorageError as err:
        print("Couldn't load demo data:", err)

ROUTES = {
    "/": login.build,
    "/register": register.build,
    "/join": join.build,
    "/discover": discover.build,
    "/requests": requests_view.build,
    "/community": community.build,
    "/profile": profile.build,
}
PUBLIC_ROUTES = {"/", "/register", "/join"}
# The View settings our screens use; copied across when a screen is refreshed in place.
VIEW_PARTS = ("controls", "appbar", "navigation_bar", "scroll", "padding",
              "horizontal_alignment", "vertical_alignment")


async def main(page: ft.Page):
    page.title = "SkillSwap"
    if config.IN_BROWSER and not config.API_BASE_URL:
        # In the browser a local file would be private to each visitor and lost on reload.
        page.add(ft.Text("This online version needs a mockapi.io URL. Set MOCKAPI_URL in config.py "
                         "and publish again (see README).", size=18))
        return
    app = App(page, BACKEND)
    theme.apply(page, dark=bool(await app.recall("dark_mode", False)))

    # Developer shortcut for screenshots/testing only: start logged in as a user.
    dev_user = os.environ.get("SKILLSWAP_DEV_AUTOLOGIN")
    if dev_user:
        users = [User.from_dict(d) for d in BACKEND.list("users")]
        app.user = next((u for u in users if u.name.lower() == dev_user.lower()), None)
        if app.user:
            app.incoming_count = app.count_incoming(load_swaps(BACKEND))
    if app.user is None:
        await app.restore_login()      # stay logged in after a server restart or lost connection

    latest_navigation = 0

    async def show_route(e=None):
        nonlocal latest_navigation
        latest_navigation += 1
        this_navigation = latest_navigation
        route = page.route.split("?")[0] or "/"
        if route not in ROUTES:
            route = "/"                                   # unknown route: fall back to login
        if route not in PUBLIC_ROUTES and app.user is None:
            route = "/"                                   # must log in first
        if route in ("/", "/register") and app.user is not None:
            route = "/discover"                           # already logged in
        try:
            view = await ROUTES[route](app)
        except StorageError as err:
            view = widgets.error_view(app, route, str(err))
        except Exception:
            # A bug on one screen shouldn't kill the whole session (Flet's red error box).
            traceback.print_exc()
            view = widgets.error_view(app, route, "Something went wrong on this screen. Please try again.")
        if this_navigation != latest_navigation:
            return      # a newer navigation started while this screen loaded; let that one win
        app.requests_icon = view.navigation_bar.data if view.navigation_bar else None
        current = page.views[-1] if page.views else None
        if current is not None and current.route == view.route:
            # Refreshing the same screen: keep the View and swap in the new contents.
            # Replacing the View would break any dialog that's open or still closing
            # (it would stay on screen and could never be closed).
            for name in VIEW_PARTS:
                setattr(current, name, getattr(view, name))
        else:
            page.views.clear()
            page.views.append(view)
        page.update()

    async def poll_for_requests():
        """Every few seconds, check for new incoming swap requests (live badge)."""
        while True:
            await asyncio.sleep(config.POLL_SECONDS)
            if app.user is None:
                continue
            try:
                count = app.count_incoming(await app.run(load_swaps, BACKEND))
                if count == app.incoming_count:
                    continue
                if count > app.incoming_count:
                    app.toast("New request! Check your Requests tab.", icon=ft.Icons.NOTIFICATIONS_ACTIVE)
                app.set_incoming_count(count)
                if page.route == "/requests":
                    await show_route()
            except StorageError:
                continue                     # offline for a moment: try again next time
            except Exception:
                traceback.print_exc()        # keep the live badge running whatever happens

    app.refresh = show_route
    page.on_route_change = show_route
    poller = page.run_task(poll_for_requests)
    page.on_close = lambda e: poller.cancel()
    await show_route()


if __name__ == "__main__":
    ft.run(main)
