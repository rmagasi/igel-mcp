"""The device settings report against a real UMS database, any type."""

import pytest

import igel_mcp.server as server

pytestmark = pytest.mark.lab


@pytest.fixture(autouse=True)
def use_lab_backend(backend, monkeypatch):
    monkeypatch.setattr(server, "backend", lambda: backend)
    server._PAGE_CLASSES.clear()


def test_report_reads_the_configuration_pages(backend):
    out = server.ums_device_settings_report(include_all=True)
    total = backend.known("fleet_device_count").as_records()[0]["n"]
    assert out["devices_total"] == total
    assert 0 < out["devices_with_device_settings"] <= total
    assert any("comes from the UMS itself" in n for n in out["notes"]), out["notes"]
    kinds = {r["setting"]: r.get("kind") for r in out["settings"]}
    # hardware detection is never a person's setting, the keyboard layout always is
    if "x.drivers.currentdriver" in kinds:
        assert kinds["x.drivers.currentdriver"]
    if "userinterface.keyboard.layout" in kinds:
        assert kinds["userinterface.keyboard.layout"] is None
    for r in out["settings"]:
        assert r["active"] + r["overridden"] >= r["devices"]


def test_default_list_holds_only_settings_made_by_a_person():
    out = server.ums_device_settings_report()
    for device in out["devices"]:
        assert device["settings"] and all("kind" not in e for e in device["settings"])


def test_report_agrees_with_effective_settings():
    out = server.ums_device_settings_report(max_devices=5)
    for device in out["devices"]:
        for entry in device["settings"]:
            if "instance" in entry:
                continue
            eff = server.ums_effective_settings(device["device"], entry["setting"])
            if eff.get("ambiguous"):
                continue
            row = next(r for r in eff["settings"] if r["setting"] == entry["setting"])
            if entry["status"] == "active":
                assert row["source"] == "device setting", (device["device"], entry, row)
            else:
                assert row["source"] == entry["by"], (device["device"], entry, row)
