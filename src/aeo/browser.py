"""Approval-gated, ephemeral Playwright browser inspection."""

from __future__ import annotations

import ipaddress
import socket
from typing import Any
from urllib.parse import urlsplit

from aeo.core import AEOError

MAX_PAGE_TEXT_CHARS = 20_000


def validate_browser_url(url: str) -> str:
    """Allow only public HTTP(S) URLs; reject credentials and non-public destinations."""
    if not isinstance(url, str) or not url.strip() or len(url) > 4096:
        raise AEOError("Browser URL must be a non-empty URL of at most 4096 characters.")
    try:
        parsed = urlsplit(url.strip())
        if parsed.scheme.lower() not in {"http", "https"}:
            raise AEOError("Browser navigation supports only HTTP and HTTPS URLs.")
        if parsed.username is not None or parsed.password is not None:
            raise AEOError("Browser URLs must not contain embedded credentials.")
        host = parsed.hostname
        if not host:
            raise AEOError("Browser URL must include a hostname.")
        if host.lower() in {"localhost", "localhost.localdomain"} or host.endswith(".localhost"):
            raise AEOError("Localhost and local-network browser destinations are blocked.")
        try:
            addresses = [ipaddress.ip_address(host)]
        except ValueError:
            try:
                port = parsed.port or (80 if parsed.scheme.lower() == "http" else 443)
                resolved = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
                addresses = [ipaddress.ip_address(item[4][0]) for item in resolved]
            except OSError as exc:
                raise AEOError(f"Could not safely resolve browser destination: {exc}") from exc
        if not addresses or any(not address.is_global for address in addresses):
            raise AEOError("Browser destination resolves to a non-public IP address; blocked.")
    except ValueError as exc:
        raise AEOError(f"Invalid browser URL: {exc}") from exc
    return url.strip()


def inspect_url(url: str, *, approved: bool = False, timeout_ms: int = 15000) -> dict[str, Any]:
    """Open one public URL in a fresh headless context and return bounded page text."""
    if approved is not True:
        raise AEOError("Explicit interactive approval is required before browser navigation.")
    if (
        isinstance(timeout_ms, bool)
        or not isinstance(timeout_ms, int)
        or not 1000 <= timeout_ms <= 60000
    ):
        raise AEOError("Browser timeout must be between 1000 and 60000 milliseconds.")
    target = validate_browser_url(url)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise AEOError(
            "Playwright is optional. Install it with: python -m pip install -e \".[browser]\" "
            "and install Chromium with: python -m playwright install chromium"
        ) from exc

    def guard_route(route: Any, request: Any) -> None:
        try:
            validate_browser_url(request.url)
        except AEOError:
            route.abort()
        else:
            route.continue_()

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                context = browser.new_context(accept_downloads=False)
                try:
                    page = context.new_page()
                    page.route("**/*", guard_route)
                    response = page.goto(target, wait_until="domcontentloaded", timeout=timeout_ms)
                    title = page.title()
                    body_data = page.locator("body").evaluate(
                        "(element) => ({\n"
                        "text: element.innerText.slice(0, 20000), "
                        "length: element.innerText.length})"
                    )
                    bounded_text = body_data["text"]
                    return {
                        "url": page.url,
                        "title": title[:500],
                        "http_status": response.status if response is not None else None,
                        "text": bounded_text,
                        "text_truncated": body_data["length"] > MAX_PAGE_TEXT_CHARS,
                        "browser": "chromium",
                        "headless": True,
                        "persistent_profile": False,
                    }
                finally:
                    context.close()
            finally:
                browser.close()
    except AEOError:
        raise
    except Exception as exc:
        raise AEOError(f"Browser inspection failed: {type(exc).__name__}: {exc}") from exc
