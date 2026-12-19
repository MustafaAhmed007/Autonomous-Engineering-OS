from __future__ import annotations

import socket

import pytest

from aeo.browser import inspect_url, validate_browser_url
from aeo.core import AEOError


def test_browser_url_accepts_public_ip_literal():
    assert validate_browser_url("https://8.8.8.8/") == "https://8.8.8.8/"


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.com/",
        "https://user:password@example.com/",
        "http://localhost/",
        "http://127.0.0.1/",
        "http://192.168.1.10/",
        "http://[::1]/",
    ],
)
def test_browser_url_rejects_unsafe_destinations(url: str):
    with pytest.raises(AEOError):
        validate_browser_url(url)


def test_browser_url_rejects_hostname_resolving_to_private_ip(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 443))],
    )
    with pytest.raises(AEOError, match="non-public"):
        validate_browser_url("https://example.test/")


def test_browser_inspection_requires_explicit_approval():
    with pytest.raises(AEOError, match="approval"):
        inspect_url("https://8.8.8.8/", approved=False)


def test_browser_inspection_uses_fresh_context_and_bounds_page_text(
    monkeypatch: pytest.MonkeyPatch,
):
    import sys
    from types import ModuleType, SimpleNamespace

    import aeo.browser as browser_module

    monkeypatch.setattr(
        browser_module.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (
                browser_module.socket.AF_INET,
                browser_module.socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 443),
            )
        ],
    )
    state = {"context_closed": False, "browser_closed": False, "route_continued": False}

    class FakeRoute:
        def abort(self):
            raise AssertionError("safe request unexpectedly aborted")

        def continue_(self):
            state["route_continued"] = True

    class FakePage:
        url = "https://example.test/final"

        def route(self, pattern, handler):
            self.route_handler = handler

        def goto(self, url, **kwargs):
            self.route_handler(FakeRoute(), SimpleNamespace(url=url))
            return SimpleNamespace(status=200)

        def title(self):
            return "Fixture page"

        def locator(self, selector):
            return SimpleNamespace(
                evaluate=lambda expression: {"text": "x" * 20000, "length": 20001}
            )

    class FakeContext:
        def new_page(self):
            return FakePage()

        def close(self):
            state["context_closed"] = True

    class FakeBrowser:
        def new_context(self, **kwargs):
            assert kwargs == {"accept_downloads": False}
            return FakeContext()

        def close(self):
            state["browser_closed"] = True

    class FakeChromium:
        def launch(self, *, headless):
            assert headless is True
            return FakeBrowser()

    class FakeManager:
        def __enter__(self):
            return SimpleNamespace(chromium=FakeChromium())

        def __exit__(self, *args):
            return False

    package = ModuleType("playwright")
    package.__path__ = []
    sync_api = ModuleType("playwright.sync_api")
    sync_api.sync_playwright = lambda: FakeManager()
    monkeypatch.setitem(sys.modules, "playwright", package)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", sync_api)

    result = inspect_url("https://example.test", approved=True)

    assert result["title"] == "Fixture page"
    assert result["http_status"] == 200
    assert len(result["text"]) == 20000
    assert result["text_truncated"] is True
    assert result["persistent_profile"] is False
    assert state == {
        "context_closed": True,
        "browser_closed": True,
        "route_continued": True,
    }
