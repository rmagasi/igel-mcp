"""IMI client and tool logic on recorded IMI v3 answers (UMS 12.15.100)."""

import base64
import json
from pathlib import Path

import httpx
import pytest

from igel_mcp import imi_service as svc
from igel_mcp.config import ImiConfig
from igel_mcp.imi import ImiClient, ImiError, check_request
from igel_mcp.masking import MASK, mask_json

FIX = Path(__file__).parents[1] / "fixtures" / "ums-12.15.100" / "imi"

ROUTES = {
    ("thinclients", ""): "thinclients",
    ("thinclients", "details"): "thinclients_details",
    ("thinclients", "loginhistory"): "thinclients_loginhistory",
    ("thinclients/91", "details"): "thinclient_details",
    ("thinclients/91", "networkadapters"): "thinclient_networkadapters",
    ("thinclients/91", "deviceattributes"): "thinclient_deviceattributes",
    ("thinclients/91", "online"): "thinclient_online",
    ("thinclients/91/assignments/profiles", ""): "thinclient_profile_assignments",
    ("thinclients/96/assignments/profiles", ""): "thinclient2_profile_assignments",
    ("directories/tcdirectories", ""): "tcdirectories",
    ("directories/tcdirectories", "children"): "tcdirectories_children",
    ("directories/tcdirectories/92/assignments/profiles", ""): "tcdirectory_profile_assignments",
    ("profiles", ""): "profiles",
    ("profiles/99/assignments/thinclients", ""): "profile_assign_thinclients",
    ("profiles/99/assignments/tcdirectories", ""): "profile_assign_tcdirectories",
    ("firmwares", ""): "firmwares",
    ("assetinfo", ""): "assetinfo",
    ("assethistory", ""): "assethistory",
}
CFG = ImiConfig(url="https://ums.example.test:8443", user="reader", password="s3cret-pw",
                ca_file="", timeout_s=10, max_rows=200)


class FakeUms:
    def __init__(self, expire_after: int | None = None):
        self.requests: list[tuple[str, str, str]] = []
        self.logins = 0
        self.expire_after = expire_after
        self.auth_headers: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/umsapi/v3/")
        facets = request.url.params.get("facets", "")
        self.requests.append((request.method, path, facets))
        if path == "login":
            self.logins += 1
            self.auth_headers.append(request.headers.get("authorization", ""))
            return httpx.Response(200, json={"message": "JSESSIONID=x"},
                                  headers={"set-cookie": f"JSESSIONID=s{self.logins}; Path=/"})
        if path == "logout":
            return httpx.Response(200, json={})
        if self.expire_after is not None and len(self.requests) == self.expire_after:
            return httpx.Response(401, json={"message": "session expired"})
        if path.startswith("directories/tcdirectories/") and path.endswith("/assignments/profiles") \
                and (path, facets) not in ROUTES:
            return httpx.Response(200, json=[])
        name = ROUTES.get((path, facets))
        if not name:
            return httpx.Response(404, json={"message": "no endpoint"})
        return httpx.Response(200, json=json.loads((FIX / f"{name}.json").read_text("utf-8")))


@pytest.fixture
def ums():
    return FakeUms()


@pytest.fixture
def reader(ums):
    client = ImiClient(CFG, transport=httpx.MockTransport(ums))
    yield svc.Reader(client)
    client.close()


# -- allowlist -----------------------------------------------------------------

@pytest.mark.parametrize("path,facets", [
    ("thinclients/91", ["shadow"]),
    ("thinclients", ["shadow"]),
    ("thinclientview/5", ["shadow"]),
    ("thinclients", ["online"]),
    ("thinclientview/5", []),
    ("thinclients/91", ["details", "shadow"]),
    ("thinclients/91", ["whatever"]),
    ("thinclients/91/deletetcoffline", []),
    ("thinclients/../login", []),
    ("serverstatus", []),
    ("thinclients/91/assignments/profiles/1", []),
])
def test_refused_requests(path, facets):
    with pytest.raises(ImiError):
        check_request(path, facets)


@pytest.mark.parametrize("path,facets", [
    ("thinclients", ["details"]), ("thinclients/91", ["online"]),
    ("directories/tcdirectories", ["children"]), ("profiles/5/assignments/tcdirectories", []),
])
def test_allowed_requests(path, facets):
    check_request(path, facets)


def test_shadow_never_sent(ums):
    client = ImiClient(CFG, transport=httpx.MockTransport(ums))
    with pytest.raises(ImiError):
        client.get("thinclients/91", ["shadow"])
    assert ums.requests == []
    client.close()


# -- session -------------------------------------------------------------------

def test_only_get_besides_login_and_logout(ums, reader):
    svc.get_device(reader, "tc01", check_online=True)
    svc.directory_tree(reader, include_profiles=True)
    svc.profile_assignments(reader, "Test-Direct")
    reader.client.close()
    methods = {(m, p) for m, p, _ in ums.requests if m != "GET"}
    assert methods == {("POST", "login"), ("POST", "logout")}
    assert all("shadow" not in f for _, _, f in ums.requests)


def test_login_once_with_basic_auth(ums, reader):
    svc.list_devices(reader, None, None, None, False, 50)
    svc.list_profiles(reader)
    assert ums.logins == 1
    assert ums.auth_headers[0] == "Basic " + base64.b64encode(b"reader:s3cret-pw").decode()


def test_relogin_after_expired_session():
    ums = FakeUms(expire_after=3)
    client = ImiClient(CFG, transport=httpx.MockTransport(ums))
    r = svc.Reader(client)
    svc.list_devices(r, None, None, None, False, 50)
    assert ums.logins == 2
    client.close()


def test_login_refused():
    def handler(request):
        return httpx.Response(401, json={})
    client = ImiClient(CFG, transport=httpx.MockTransport(handler))
    with pytest.raises(ImiError, match="login refused"):
        client.get("thinclients")
    client.close()


def test_server_error_without_stack_trace():
    def handler(request):
        if request.url.path.endswith("/login"):
            return httpx.Response(200, json={})
        return httpx.Response(500, json={"message": "Internal Error", "errorCode": "ITG-FF001",
                                         "stackTrace": "jakarta.servlet.ServletException at org.x"})
    client = ImiClient(CFG, transport=httpx.MockTransport(handler))
    with pytest.raises(ImiError) as info:
        client.get("thinclients")
    assert "ITG-FF001" in str(info.value) and "jakarta" not in str(info.value)
    client.close()


def test_password_not_in_repr():
    assert "s3cret" not in repr(CFG)


# -- tool logic ----------------------------------------------------------------

def test_directory_paths(reader):
    rows = svc.directory_tree(reader, include_profiles=True)["rows"]
    assert [r["path"] for r in rows] == ["Lab", "Lab/Office", "Lab/Test"]
    assert rows[0]["profiles"] == ["Base"]
    assert {r["path"]: r["devices_direct"] for r in rows} == {"Lab": 0, "Lab/Office": 1, "Lab/Test": 1}


def test_profile_order_from_ums(reader):
    res = svc.device_profiles(reader, "tc02")
    assert [(p["position"], p["profile"], p["assigned_via"]) for p in res["profiles_by_priority"]] == [
        (0, "Test-Tie-2", "directory Lab/Test"),
        (1, "Test-Tie-1", "directory Lab/Test"),
        (2, "Base", "directory Lab"),
    ]


@pytest.mark.parametrize("key", ["tc01", "TC01", "91", "AABBCC000001", "aa:bb:cc:00:00:01"])
def test_resolve_device(reader, key):
    assert svc.resolve(reader, key)["name"] == "tc01"


def test_resolve_unknown(reader):
    with pytest.raises(ImiError, match="no device"):
        svc.resolve(reader, "nope")


def test_list_devices_filters(reader):
    rows = svc.list_devices(reader, None, None, "12.10.1+2", False, 50)["rows"]
    assert [r["name"] for r in rows] == ["tc01", "tc02"]
    assert rows[0]["directory"] == "Lab/Office"
    assert svc.list_devices(reader, None, "test", None, False, 50)["rows"][0]["name"] == "tc02"
    capped = svc.list_devices(reader, None, None, None, False, 1)
    assert capped["row_count"] == 1 and capped["truncated"]


def test_devices_in_directory(reader):
    assert svc.devices_in_directory(reader, "Lab", True, 50)["row_count"] == 2
    assert svc.devices_in_directory(reader, "Lab", False, 50)["row_count"] == 0
    assert svc.devices_in_directory(reader, "Lab/Office", True, 50)["rows"][0]["name"] == "tc01"


def test_get_device(reader):
    res = svc.get_device(reader, "tc01", check_online=True)
    assert res["online_now"] is True
    assert res["network_adapters"][0]["name"] == "ens33"
    assert res["device"]["os_version"] == "12.10.1+2"
    assert "links" not in res["details"]


def test_profile_assignments(reader):
    res = svc.profile_assignments(reader, "test-direct")
    assert res["profileid"] == 99 and res["devices_direct"][0]["name"] in ("tc01", "tc02")


def test_firmwares_count_devices(reader):
    assert svc.list_firmwares(reader)["rows"][0]["devices"] == 2


def test_assets_empty_ok(reader):
    assert svc.assets(reader, False, None, 50)["row_count"] == 0
    assert svc.assets(reader, True, None, 50)["row_count"] == 0


def test_mask_json():
    data, n = mask_json({"name": "x", "password": "abc", "nested": [{"value": "<001" + "a1" * 12 + ">"}],
                         "token": "", "hash": "$2a$10$abcdefghijklmnopqrstuv"})
    assert data["password"] == MASK and data["nested"][0]["value"] == MASK and data["hash"] == MASK
    assert data["token"] == "" and data["name"] == "x" and n == 3


@pytest.mark.parametrize("exc, expect", [
    (httpx.ConnectTimeout("timed out"), "no answer from ums.example.test:8443"),
    (httpx.ReadTimeout("timed out"), "accepted the connection but did not answer"),
])
def test_timeouts_name_the_address(exc, expect):
    def boom(request):
        raise exc
    client = ImiClient(CFG, transport=httpx.MockTransport(boom))
    with pytest.raises(ImiError, match=expect):
        client.get("thinclients")


def test_tls_context_keeps_the_system_store_and_adds_the_ca_file(tmp_path):
    import ssl

    from igel_mcp import serversetup as ss
    from igel_mcp import tlsutil
    pem, _ = ss.self_signed(["ums01.example.local"])
    ca = tmp_path / "ca.pem"
    ca.write_bytes(pem)
    base = tlsutil.context()
    with_file = tlsutil.context(str(ca))
    assert base.verify_mode == ssl.CERT_REQUIRED and base.check_hostname
    assert with_file.cert_store_stats()["x509_ca"] == base.cert_store_stats()["x509_ca"] + 1
    assert with_file.verify_flags & ssl.VERIFY_X509_PARTIAL_CHAIN


def test_name_mismatch_is_explained():
    from igel_mcp import tlsutil
    msg = tlsutil.explain("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, "
                          "certificate is not valid for 'localhost'. (_ssl.c:1006)", "localhost")
    assert "not issued for 'localhost'" in msg
    assert tlsutil.explain("CERTIFICATE_VERIFY_FAILED unable to get local issuer certificate", "x") is None
