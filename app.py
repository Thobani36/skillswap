"""
App context: one object per user session, shared by every screen.
It holds the page, the storage backend, the logged-in user and small helpers.
"""

import asyncio

import flet as ft

import auth
import config
from models import User
from storage import StorageError
from swaps import load_swaps

PREFS_TIMEOUT = 2   # seconds; the browser normally answers device-storage calls in well under one


class App:
    def __init__(self, page: ft.Page, backend):
        self.page = page
        self.backend = backend
        self.prefs = ft.SharedPreferences()   # remembered on this device between sessions
        self.user: User | None = None
        self.incoming_count = 0
        self.requests_icon: ft.Icon | None = None   # carries the live badge (set by main.py)
        self.requests_tab = "incoming"
        self.refresh = None                   # set in main.py: rebuilds the current screen

    async def _prefs(self, action):
        """Run a device-storage call, e.g. `lambda prefs: prefs.get("dark_mode")`.

        When a browser reconnects after the server restarted, it ignores our storage
        service (its id clashes with the one it had before the restart) and never
        answers. So if there's no answer quickly, swap in a fresh service and try again.
        """
        try:
            return await asyncio.wait_for(action(self.prefs), PREFS_TIMEOUT)
        except (RuntimeError, TimeoutError):
            self.prefs = ft.SharedPreferences()
            self.page.update()                      # send the new service to the browser
            return await asyncio.wait_for(action(self.prefs), 5)

    async def remember(self, key: str, value) -> None:
        """Save a preference on this device. Never worth crashing over, so failures are ignored."""
        try:
            await self._prefs(lambda prefs: prefs.set(key, value))
        except (RuntimeError, TimeoutError) as err:
            print(f"Couldn't save preference {key!r}: {err!r}")

    async def recall(self, key: str, default=None):
        """Read a preference saved on this device (or `default` if that fails)."""
        try:
            value = await self._prefs(lambda prefs: prefs.get(key))
        except (RuntimeError, TimeoutError) as err:
            print(f"Couldn't read preference {key!r}: {err!r}")
            return default
        return default if value is None else value

    async def run(self, func, *args, **kwargs):
        """Run a slow (network/file) call in a worker thread so the UI never freezes.

        In the browser version there are no threads, so it runs directly (Python runs
        in a background web worker there, so the screen still doesn't freeze).
        """
        if config.IN_BROWSER:
            return func(*args, **kwargs)
        return await asyncio.to_thread(func, *args, **kwargs)

    async def go(self, route: str) -> None:
        if self.page.route == route:
            await self.refresh()              # same route: on_route_change won't fire
        else:
            await self.page.push_route(route)

    def close_dialog(self, dialog: ft.AlertDialog) -> None:
        """Close this dialog. (page.pop_dialog() closes the newest one, which may be a toast.)"""
        dialog.open = False
        dialog.update()

    def toast(self, message: str, error: bool = False, icon=None) -> None:
        content = ft.Text(message, color=ft.Colors.ON_ERROR_CONTAINER if error else None)
        if icon:
            content = ft.Row([ft.Icon(icon, color=ft.Colors.INVERSE_PRIMARY, size=20),
                              ft.Text(message, expand=True)], spacing=10)
        self.page.show_dialog(
            ft.SnackBar(
                content=content,
                bgcolor=ft.Colors.ERROR_CONTAINER if error else None,
                show_close_icon=error,
            )
        )

    def count_incoming(self, swaps) -> int:
        return sum(1 for s in swaps if s.status == "pending" and s.to_id == self.user.id)

    def set_incoming_count(self, count: int) -> None:
        """Update the red badge on the Requests tab."""
        self.incoming_count = count
        if self.requests_icon is not None:
            self.requests_icon.badge = ft.Badge(label=str(count)) if count else None
            self.requests_icon.update()

    async def _logged_in(self, user: User) -> None:
        self.user = user
        self.page.session.store.set("user_id", user.id)
        try:
            self.incoming_count = self.count_incoming(await self.run(load_swaps, self.backend))
        except StorageError:
            self.incoming_count = 0

    async def save_login(self, user: User) -> None:
        """Remember the login on this device, so a new session can log straight back in."""
        await self.remember("login", f"{user.id}:{auth.login_token(user)}")

    async def restore_login(self) -> None:
        """Log back in with the login saved on this device, if there is one.

        Every so often the browser ends up in a brand-new session: free hosts restart the
        server after it has been idle, and a dropped connection can't always be resumed.
        Without this, the user would be thrown back to the login screen each time.
        """
        user_id, _, token = str(await self.recall("login", "") or "").partition(":")
        if not token:
            return
        try:
            user = await self.run(auth.user_for_token, self.backend, user_id, token)
        except StorageError:
            return                                  # offline for a moment; keep the saved login
        if user is None:
            await self.remember("login", "")        # account deleted, or renamed on another device
            return
        await self._logged_in(user)

    async def sign_in(self, user: User) -> None:
        await self._logged_in(user)
        await self.remember("last_name", user.name)
        await self.save_login(user)
        await self.go("/discover")

    async def sign_out(self) -> None:
        self.user = None
        self.incoming_count = 0
        if self.page.session.store.contains_key("user_id"):   # remove() raises if it's missing
            self.page.session.store.remove("user_id")
        await self.remember("login", "")            # forget the saved login on this device
        await self.go("/")

    async def set_dark_mode(self, dark: bool) -> None:
        self.page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        self.page.update()
        await self.remember("dark_mode", dark)
