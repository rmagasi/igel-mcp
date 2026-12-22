"""The IMI session cache for permission-bound clients: one session per account."""

import dataclasses

import pytest

from igel_mcp import server as s


@dataclasses.dataclass(frozen=True)
class _Config:
    url: str = "https://ums.example:8443"
    user: str = ""
    password: str = ""


class _Client:
    def __init__(self, cfg, account_hint=""):
        self.cfg, self.closed = cfg, False

    def close(self):
        self.closed = True


@pytest.fixture
def cache(monkeypatch):
    monkeypatch.setattr(s, "load_imi_config", lambda require_account=False: _Config())
    monkeypatch.setattr(s, "ImiClient", _Client)
    monkeypatch.setattr(s, "_IMI_ACCOUNTS", type(s._IMI_ACCOUNTS)())
    return s._IMI_ACCOUNTS


def test_same_account_reuses_the_session(cache):
    first = s._imi_for_account("anna", "pw-1")
    assert s._imi_for_account("anna", "pw-1") is first
    assert (first.cfg.user, first.cfg.password) == ("anna", "pw-1")
    assert len(cache) == 1


def test_another_password_or_user_gets_its_own_session(cache):
    first = s._imi_for_account("anna", "pw-1")
    assert s._imi_for_account("anna", "pw-2") is not first
    assert s._imi_for_account("ben", "pw-1") is not first
    assert len(cache) == 3


def test_user_and_password_are_not_run_together(cache):
    # "ab" + "c" and "a" + "bc" are different accounts
    assert s._imi_for_account("ab", "c") is not s._imi_for_account("a", "bc")


def test_oldest_session_is_closed_when_the_cache_is_full(cache, monkeypatch):
    monkeypatch.setattr(s, "_IMI_ACCOUNTS_MAX", 2)
    first = s._imi_for_account("u1", "p")
    second = s._imi_for_account("u2", "p")
    s._imi_for_account("u1", "p")            # u1 is the most recent again
    s._imi_for_account("u3", "p")
    assert second.closed and not first.closed
    assert len(cache) == 2
