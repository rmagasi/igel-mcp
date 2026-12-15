"""Read-only client for the IGEL Management Interface (IMI) v3.

Only GET requests on an allowlist of documented resources, plus login and
logout. Never the shadow facet (it returns VNC credentials). The online
facet contacts the device, so it is allowed for one device at a time only.
Resources: https://kb.igel.com/en/igel-management-interface/current/device

Not used: thinclientview/{viewId}. On UMS 12.15.100 it answers HTTP 500
(ITG-FF001) for numeric IDs and for the view UUID alike.
"""

from __future__ import annotations

import atexit
import logging
import re
import ssl
import threading
from typing import Any, Iterable

import httpx

from igel_mcp import tlsutil

from igel_mcp.config import ImiConfig
from igel_mcp.masking import mask_json


# httpx logs every request at INFO, keep stderr quiet in stdio mode
logging.getLogger("httpx").setLevel(logging.WARNING)


class ImiError(RuntimeError):
    """An IMI request failed or was refused before it was sent."""


_ALLOWED_PATHS = tuple(re.compile(p) for p in (
    r"thinclients",
    r"thinclients/\d+",
    r"thinclients/\d+/assignments/profiles",
    r"directories/tcdirectories",
    r"directories/tcdirectories/\d+",
    r"directories/tcdirectories/\d+/assignments/profiles",
    r"profiles",
    r"profiles/\d+",
    r"profiles/\d+/assignments/(thinclients|tcdirectories)",
    r"firmwares",
    r"firmwares/\d+",
    r"assetinfo",
    r"assethistory",
))
_ALLOWED_FACETS = frozenset({"details", "networkadapters", "deviceattributes", "loginhistory",
                             "online", "children"})
_ONE_DEVICE = re.compile(r"thinclients/\d+")


def check_request(path: str, facets: Iterable[str] = ()) -> None:
    """Raise ImiError unless the GET request is on the allowlist."""
    if not any(p.fullmatch(path) for p in _ALLOWED_PATHS):
        raise ImiError(f"IMI resource not allowed: {path!r}")
    for facet in facets:
        if facet == "shadow":
            raise ImiError("the shadow facet is never requested (it returns VNC credentials)")
        if facet not in _ALLOWED_FACETS:
            raise ImiError(f"IMI facet not allowed: {facet!r}")
        if facet == "online" and not _ONE_DEVICE.fullmatch(path):
            raise ImiError("the online facet contacts the device, it is allowed for one device only")


class ImiClient:
    """One IMI session, logged in on first use and logged out at exit."""

    def __init__(self, cfg: ImiConfig, transport: httpx.BaseTransport | None = None,
                 account_hint: str = "IGEL_MCP_IMI_USER and IGEL_MCP_IMI_PASSWORD") -> None:
        self.cfg = cfg
        self.account_hint = account_hint
        verify: Any = tlsutil.context(cfg.ca_file)
        self._http = httpx.Client(base_url=cfg.base_url, verify=verify, timeout=cfg.timeout_s,
                                  transport=transport, follow_redirects=False,
                                  headers={"Accept": "application/json"})
        self._lock = threading.Lock()
        self._logged_in = False
        atexit.register(self.close)

    # -- session ---------------------------------------------------------------

    def _send(self, method: str, path: str, **kw: Any) -> httpx.Response:
        try:
            return self._http.request(method, path, **kw)
        except httpx.ConnectTimeout:
            u = httpx.URL(self.cfg.url)
            raise ImiError(f"no answer from {u.host}:{u.port or 443} within {self.cfg.timeout_s} s: "
                           "check host and port in IGEL_MCP_IMI_URL (the UMS web port, usually 8443) "
                           "and firewalls") from None
        except httpx.TimeoutException:
            raise ImiError(f"the IMI at {self.cfg.url} accepted the connection but did not answer "
                           f"within {self.cfg.timeout_s} s: the UMS server may be busy or still "
                           "starting") from None
        except httpx.ConnectError as exc:
            if "CERTIFICATE_VERIFY_FAILED" in str(exc):
                clear = tlsutil.explain(str(exc), httpx.URL(self.cfg.url).host)
                raise ImiError(clear or "the UMS web certificate is not trusted, set IGEL_MCP_IMI_CA_FILE "
                               "to the CA that issued it (the setup wizard's Check certificate does it)") from None
            raise ImiError(f"cannot reach the IMI at {self.cfg.url}: {exc}") from None
        except httpx.HTTPError as exc:
            raise ImiError(f"IMI request failed: {exc}") from None

    def _login(self) -> None:
        r = self._send("POST", "login", auth=(self.cfg.user, self.cfg.password))
        if r.status_code == 401:
            raise ImiError(f"IMI login refused, check {self.account_hint}")
        if r.status_code == 403:
            raise ImiError("IMI refused (403): the UMS license may not include the IMI "
                           "(UMS Standard or higher)")
        if r.status_code != 200:
            raise ImiError(f"IMI login failed with HTTP {r.status_code}")
        self._logged_in = True

    def close(self) -> None:
        with self._lock:
            if self._logged_in:
                try:
                    self._http.post("logout")
                except Exception:
                    pass
                self._logged_in = False
            self._http.close()
        atexit.unregister(self.close)

    # -- reading ---------------------------------------------------------------

    def get(self, path: str, facets: Iterable[str] = ()) -> tuple[Any, int]:
        """GET one allowed resource. Returns the masked JSON and the number of
        masked values."""
        facets = tuple(facets)
        check_request(path, facets)
        params = {"facets": ",".join(facets)} if facets else None
        with self._lock:
            if not self._logged_in:
                self._login()
            r = self._send("GET", path, params=params)
            if r.status_code == 401:  # session expired
                self._logged_in = False
                self._login()
                r = self._send("GET", path, params=params)
        if r.status_code == 403:
            raise ImiError("IMI refused (403): the UMS account has no permission for this object")
        if r.status_code == 404:
            raise ImiError(f"not found in the UMS: {path}")
        if r.status_code != 200:
            raise ImiError(f"IMI answered HTTP {r.status_code} for {path}{_reason(r)}")
        try:
            data = r.json()
        except ValueError:
            raise ImiError(f"IMI answer for {path} is not JSON") from None
        return mask_json(data)


def _reason(r: httpx.Response) -> str:
    """The IMI's message and error code, never a server stack trace."""
    try:
        j = r.json()
    except ValueError:
        return ""
    if not isinstance(j, dict):
        return ""
    parts = [str(j[k]) for k in ("message", "errorCode") if j.get(k)]
    return (": " + ", ".join(parts))[:200] if parts else ""
