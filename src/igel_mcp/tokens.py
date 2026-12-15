"""Bearer tokens for server mode.

The client keeps the token, the server keeps only its SHA-256 hash, so the
server's env file never holds a usable secret and one client can be revoked
by removing its line. An entry can carry an end date (until=YYYY-MM-DD), the
token is refused from the day after.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass

NAME = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
HEX = re.compile(r"^[0-9a-f]{64}$")
#: full: database and IMI with the server's accounts. imi: permission-bound,
#: IMI only, under the UMS account the client sends with every request.
MODES = ("full", "imi")


@dataclass(frozen=True)
class Client:
    name: str
    mode: str = "full"
    until: dt.date | None = None

    def expired(self, today: dt.date | None = None) -> bool:
        return self.until is not None and (today or dt.date.today()) > self.until


def token_hash(token: str) -> str:
    return hashlib.sha256(token.strip().encode("utf-8")).hexdigest()


def new_token(name: str, mode: str = "full", until: dt.date | None = None) -> tuple[str, str]:
    """(token for the client, name:hash[:imi][:until=YYYY-MM-DD] entry for the server)."""
    if not NAME.match(name or ""):
        raise ValueError("client name: 1 to 40 letters, digits, dot, dash or underscore")
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    token = "igmcp_" + secrets.token_urlsafe(32)
    return token, (f"{name}:{token_hash(token)}" + (":imi" if mode == "imi" else "")
                   + (f":until={until.isoformat()}" if until else ""))


def entry_options(parts: list[str]) -> tuple[str, dt.date | None]:
    """(mode, end date) from the parts of an entry after name and hash.
    Raises ValueError on anything else."""
    mode, until = "full", None
    for part in parts:
        p = part.strip().lower()
        if p in MODES:
            mode = p
        elif p.startswith("until="):
            until = dt.date.fromisoformat(p[6:])
        else:
            raise ValueError(f"unknown part {part[:20]!r}")
    return mode, until


def parse_tokens(raw: str) -> dict[str, Client]:
    """IGEL_MCP_HTTP_TOKENS (name:hash or name:hash:imi, comma separated) to
    {hash: Client}."""
    out: dict[str, Client] = {}
    names: set[str] = set()
    for entry in (e.strip() for e in (raw or "").split(",")):
        if not entry:
            continue
        parts = [p.strip() for p in entry.split(":")]
        name, digest = (parts + ["", ""])[:2]
        digest = digest.lower()
        try:
            mode, until = entry_options(parts[2:])
            ok = 2 <= len(parts) <= 4 and bool(NAME.match(name)) and bool(HEX.match(digest))
        except ValueError:
            ok = False
        if not ok:
            raise ValueError(f"invalid token entry {entry[:20]!r}..., expected name:sha256hex, "
                             "optionally followed by :imi and :until=YYYY-MM-DD, as printed by "
                             "'igel-mcp token new'")
        if name in names:
            raise ValueError(f"client name {name!r} appears twice")
        names.add(name)
        out[digest] = Client(name, mode, until)
    return out


def client_for(header: bytes | None, tokens: dict[str, Client]) -> Client | None:
    """The client for an Authorization header value, None when not valid."""
    if not header or not header[:7].lower() == b"bearer ":
        return None
    try:
        digest = token_hash(header[7:].decode("ascii"))
    except UnicodeDecodeError:
        return None
    found = None
    for known, name in tokens.items():   # compare all, constant time each
        if hmac.compare_digest(known, digest):
            found = name
    return found
