import os
import sys
import types

import pytest

requests = pytest.importorskip("requests")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import extract


@pytest.fixture(autouse=True)
def api_key(monkeypatch):
    monkeypatch.setenv("NANONETS_API_KEY", "test-key")


def reply_with(monkeypatch, body):
    monkeypatch.setattr(extract.requests, "request",
                        lambda *args, **kwargs: types.SimpleNamespace(text=body))


def test_raw_text_is_returned(monkeypatch):
    reply_with(monkeypatch, '{"results": [{"page_data": [{"raw_text": "AZIZA"}]}]}')

    assert extract.treat("https://example.com/receipt.jpg") == "AZIZA"


@pytest.mark.parametrize("body", ["<html>Bad Gateway</html>", '{"message": "unauthorized"}', '{"results": []}'])
def test_unusable_reply_gives_empty_text(body, monkeypatch):
    reply_with(monkeypatch, body)

    assert extract.treat("https://example.com/receipt.jpg") == ""


def test_network_error_gives_empty_text(monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError("unreachable")

    monkeypatch.setattr(extract.requests, "request", fail)

    assert extract.treat("https://example.com/receipt.jpg") == ""
