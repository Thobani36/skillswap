"""Join screen ( /join ): a big QR code so classmates can open the app on their phones."""

import io
import ipaddress
import socket
from urllib.parse import urlparse

import flet as ft
import segno

import config


def lan_ip() -> str:
    """This computer's address on the Wi-Fi network (no data is actually sent)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("10.255.255.255", 1))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def join_url(page: ft.Page) -> str:
    """The address phones should open. Swaps 'localhost' for the Wi-Fi IP."""
    port = config.WEB_PORT
    if page.url:
        parsed = urlparse(page.url)
        if parsed.port:
            port = parsed.port
        if config.IN_BROWSER or parsed.hostname not in (None, "localhost", "127.0.0.1", "0.0.0.0"):
            return f"{parsed.scheme}://{parsed.netloc}"      # e.g. the InfinityFree address
    return f"http://{lan_ip()}:{port}"


def is_local_address(host: str) -> bool:
    """True for addresses only reachable on this network (localhost, 192.168.x.x, 10.x.x.x...)."""
    if host in ("localhost", "") or host.endswith(".local"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False                      # a domain name, e.g. skillswap-k9tu.onrender.com
    return ip.is_private or ip.is_loopback or ip.is_link_local


def join_note(url: str, web: bool) -> str:
    """The hint under the QR code, depending on where the app is running."""
    if not web:
        return ("Tip: start SkillSwap in web mode so phones can join:\n"
                f'flet run --web --host "*" --port {config.WEB_PORT} main.py')
    if is_local_address(urlparse(url).hostname or ""):
        return "Phones must be on the same Wi-Fi as this computer."
    return "Open it on any phone with internet."


def qr_png(text: str) -> bytes:
    buffer = io.BytesIO()
    segno.make(text, error="m").save(buffer, kind="png", scale=10, border=2)
    return buffer.getvalue()


async def build(app) -> ft.View:
    url = join_url(app.page)

    async def back(e):
        await app.go("/discover" if app.user else "/")

    note = join_note(url, web=bool(app.page.web))

    return ft.View(
        route="/join",
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
        controls=[
            ft.Column(
                [
                    ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back", on_click=back)], width=420),
                    ft.Text("Join SkillSwap", size=32, weight=ft.FontWeight.BOLD),
                    ft.Row([ft.Icon(ft.Icons.QR_CODE_SCANNER, size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Text("Scan with your phone camera", size=16, color=ft.Colors.ON_SURFACE_VARIANT)],
                           spacing=6, tight=True),
                    ft.Container(
                        content=ft.Image(src=qr_png(url), width=300, height=300),
                        bgcolor=ft.Colors.WHITE, padding=12, border_radius=20,
                    ),
                    ft.Text(url, size=20, weight=ft.FontWeight.BOLD, selectable=True, color=ft.Colors.PRIMARY),
                    ft.Text(note, size=13, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=14,
            )
        ],
    )
