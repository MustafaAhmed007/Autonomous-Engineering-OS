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
