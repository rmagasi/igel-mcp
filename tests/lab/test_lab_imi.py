"""IMI lab tests against a real, licensed UMS (IGEL_MCP_IMI_* settings)."""

import httpx
import pytest

from igel_mcp import imi_service as svc
from igel_mcp.config import load_imi_config
from igel_mcp.imi import ImiClient

pytestmark = pytest.mark.lab


class Recorder(httpx.HTTPTransport):
    def __init__(self, cfg):
        import ssl
        ctx = ssl.create_default_context(cafile=cfg.ca_file) if cfg.ca_file else True
        super().__init__(verify=ctx)
        self.seen: list[tuple[str, str]] = []

    def handle_request(self, request):
        self.seen.append((request.method, str(request.url)))
        return super().handle_request(request)


@pytest.fixture(scope="module")
def imi():
    cfg = load_imi_config()
    if cfg is None:
        pytest.skip("no IMI configured")
    rec = Recorder(cfg)
    client = ImiClient(cfg, transport=rec)
    yield client, rec
    client.close()


def test_every_tool_runs(imi):
    client, rec = imi
    r = svc.Reader(client)
    devs = svc.list_devices(r, None, None, None, True, 50)["rows"]
    assert devs, "the lab UMS has devices"
    name = devs[0]["name"]
    svc.get_device(r, name, check_online=False)
    svc.device_profiles(r, name)
    svc.directory_tree(r, include_profiles=True)
    tree = svc.directory_tree(r, include_profiles=False)["rows"]
    if tree:
        svc.devices_in_directory(r, str(tree[0]["dirid"]), True, 50)
    profs = svc.list_profiles(r)["rows"]
    if profs:
        svc.profile_assignments(r, str(profs[0]["profileid"]))
    svc.list_firmwares(r)
    svc.login_history(r, None, 50)
    svc.assets(r, False, None, 10)
    svc.assets(r, True, None, 10)


def test_online_is_live_and_boolean(imi):
    client, _ = imi
    r = svc.Reader(client)
    name = svc.list_devices(r, None, None, None, False, 1)["rows"][0]["name"]
    assert isinstance(svc.device_online(r, name)["online"], bool)


def test_no_write_no_shadow_on_the_wire(imi):
    client, rec = imi
    for method, url in rec.seen:
        assert method == "GET" or url.endswith(("/login", "/logout")), (method, url)
        assert "shadow" not in url
        assert not (method == "GET" and "online" in url and "/thinclients?" in url)


def test_profile_order_matches_database(imi, backend):
    """IMI order (as the UMS computes it) equals the database-side ranking."""
    from igel_mcp.server import ums_effective_settings
    client, _ = imi
    r = svc.Reader(client)
    for d in svc.list_devices(r, None, None, None, False, 50)["rows"]:
        imi_order = [p["profile"] for p in svc.device_profiles(r, d["name"])["profiles_by_priority"]]
        db = ums_effective_settings(d["name"], "x-no-setting-matches")
        db_order = [p["profile"] for p in db["profiles_by_priority"]]
        assert imi_order == db_order, d["name"]
