"""Client file with an encrypted token (review M6)."""

import json

import pytest

from igel_mcp import serversetup as ss

URL, TOKEN = "https://ums01.example.local:8765/mcp", "igmcp_" + "a" * 43


def test_passphrase_shape():
    p = ss.new_passphrase()
    assert len(p) == 19 and p.count("-") == 3 and not set(p) & set("0O1IL")
    assert p != ss.new_passphrase()


def test_roundtrip_and_no_plain_token_in_the_file():
    p = ss.new_passphrase()
    text = ss.client_file(URL, TOKEN, "imi", "CA PEM", "pc1", p)
    assert TOKEN not in text and "token_encrypted" in text and json.loads(text)["version"] == 2
    data = ss.read_client_file(text, p)
    assert data == {"name": "pc1", "url": URL, "token": TOKEN, "mode": "imi", "ca_pem": "CA PEM"}


def test_typed_passphrase_matches_without_dashes_and_in_lower_case():
    p = ss.new_passphrase()
    text = ss.client_file(URL, TOKEN, "full", "", "pc1", p)
    assert ss.read_client_file(text, " " + p.replace("-", " ").lower() + " ")["token"] == TOKEN


def test_missing_and_wrong_passphrase():
    text = ss.client_file(URL, TOKEN, "full", "", "pc1", ss.new_passphrase())
    with pytest.raises(ss.PassphraseNeeded):
        ss.read_client_file(text)
    with pytest.raises(ss.PassphraseNeeded):
        ss.read_client_file(text, " - ")
    with pytest.raises(ValueError, match="wrong passphrase"):
        ss.read_client_file(text, ss.new_passphrase())


@pytest.mark.parametrize("field,value", [("url", "https://evil.example/mcp"), ("mode", "imi"), ("name", "pc2")])
def test_changed_address_mode_or_name_no_longer_opens(field, value):
    p = ss.new_passphrase()
    data = json.loads(ss.client_file(URL, TOKEN, "full", "", "pc1", p))
    data[field] = value
    with pytest.raises(ValueError, match="wrong passphrase, or the client file was changed"):
        ss.read_client_file(json.dumps(data), p)


def test_weakened_or_broken_parameters_are_refused():
    p = ss.new_passphrase()
    data = json.loads(ss.client_file(URL, TOKEN, "full", "", "pc1", p))
    for change in ({"kdf": {**data["kdf"], "n": 2}}, {"kdf": {**data["kdf"], "name": "none"}},
                   {"nonce": "!!"}, {"kdf": "x"}):
        with pytest.raises(ValueError, match="damaged"):
            ss.read_client_file(json.dumps({**data, **change}), p)


def test_old_plain_files_still_open():
    text = ss.client_file(URL, TOKEN, "full", "", "pc1")
    assert json.loads(text)["version"] == 1
    assert ss.read_client_file(text)["token"] == TOKEN
    assert ss.read_client_file(text, "anything")["token"] == TOKEN
