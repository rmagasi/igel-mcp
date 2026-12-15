"""Client tokens with an end date, and the last-use line in the log (review M6)."""

import asyncio
import datetime as dt
import json
import logging

import pytest

from igel_mcp import serversetup as ss
from igel_mcp.serve import TokenGate
from igel_mcp.tokens import new_token, parse_tokens

TODAY = dt.date.today()


def test_entry_roundtrip_with_end_date():
    token, entry = new_token("pc1", "imi", TODAY + dt.timedelta(days=30))
    assert entry.endswith(f":imi:until={(TODAY + dt.timedelta(days=30)).isoformat()}")
    client = next(iter(parse_tokens(entry).values()))
    assert (client.name, client.mode, client.until) == ("pc1", "imi", TODAY + dt.timedelta(days=30))
    assert not client.expired()


def test_valid_on_the_end_date_expired_the_day_after():
    _, entry = new_token("pc1", until=TODAY)
    client = next(iter(parse_tokens(entry).values()))
    assert not client.expired(TODAY) and client.expired(TODAY + dt.timedelta(days=1))


def test_old_entries_keep_working():
    _, entry = new_token("pc1")
    client = next(iter(parse_tokens(entry).values()))
    assert client.until is None and not client.expired(TODAY + dt.timedelta(days=9999))


@pytest.mark.parametrize("tail", [":until=tomorrow", ":admin", ":imi:until=2026-13-01", ":imi:x:y"])
def test_bad_parts_are_refused(tail):
    _, entry = new_token("pc1")
    with pytest.raises(ValueError, match="invalid token entry"):
        parse_tokens(entry + tail)


def test_client_list_for_the_wizard_shows_the_end_date():
    _, a = new_token("pc1", "imi", dt.date(2027, 1, 31))
    _, b = new_token("pc2")
    rows = ss.client_entries(a + "," + b)
    assert [(r["name"], r["mode"], r["until"]) for r in rows] == [("pc1", "imi", "2027-01-31"), ("pc2", "full", "")]


def call(gate, token):
    sent, reached = [], []

    async def app(scope, receive, send):
        reached.append(True)

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "client": ("10.0.0.5", 1), "headers": [(b"authorization", f"Bearer {token}".encode())]}
    asyncio.run(gate(scope, None, send))
    return reached, sent


def test_expired_token_is_refused_with_a_clear_message(caplog):
    token, entry = new_token("pc1", until=TODAY - dt.timedelta(days=1))
    caplog.set_level(logging.INFO)
    reached, sent = call(TokenGate(None, parse_tokens(entry)), token)
    assert not reached and sent[0]["status"] == 401
    assert "expired on" in json.loads(sent[1]["body"])["error_description"]
    assert any("token expired" in r.getMessage() for r in caplog.records)
    assert token not in caplog.text


def test_last_use_is_logged_once_per_day(caplog):
    token, entry = new_token("pc1", until=TODAY + dt.timedelta(days=5))
    gate = TokenGate(None, parse_tokens(entry))
    caplog.set_level(logging.INFO)

    async def app(scope, receive, send):
        pass

    gate.app = app
    for _ in range(3):
        call(gate, token)
    lines = [r.getMessage() for r in caplog.records if "active today" in r.getMessage()]
    assert len(lines) == 1 and "pc1" in lines[0] and "10.0.0.5" in lines[0] and "valid until" in lines[0]
