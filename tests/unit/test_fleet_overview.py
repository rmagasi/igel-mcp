from igel_mcp import fleet_overview as fo

DIRS = [{"dirid": 1, "name": "Lab", "memberof": -1}, {"dirid": 2, "name": "Kiosk", "memberof": 1},
        {"dirid": 3, "name": "Old", "memberof": -1}]
PATHS = {1: "/Lab", 2: "/Lab/Kiosk", 3: "/Old"}
DEVICES = [{"tcid": i, "name": f"tc0{i}"} for i in (1, 2, 3)]


def test_profile_usage_counts_each_device_once():
    r = fo.profile_usage(
        [{"profileid": 10, "name": "Base"}, {"profileid": 11, "name": "Kiosk"},
         {"profileid": 12, "name": "Nowhere"}, {"profileid": 13, "name": "Empty dir"}],
        DEVICES, DIRS,
        [{"tcid": 1, "dirid": 2}, {"tcid": 2, "dirid": 1}, {"tcid": 9, "dirid": 1}],   # 9 is in the bin
        [{"tcid": 1, "profileid": 10}, {"tcid": 3, "profileid": 11}, {"tcid": 9, "profileid": 12}],
        [{"dirid": 1, "profileid": 10}, {"dirid": 2, "profileid": 11}, {"dirid": 3, "profileid": 13}],
        paths=PATHS)
    by = {p["profile"]: p for p in r["profiles"]}
    assert (by["Base"]["devices_reached"], by["Base"]["direct"], by["Base"]["through_directories"]) == (2, 1, 2)
    assert by["Base"]["directories"] == ["/Lab"] and by["Base"]["direct_devices"] == ["tc01"]
    assert (by["Kiosk"]["devices_reached"], by["Kiosk"]["direct"], by["Kiosk"]["through_directories"]) == (2, 1, 1)
    assert by["Nowhere"]["devices_reached"] == 0 and "directories" not in by["Nowhere"]
    assert by["Empty dir"]["devices_reached"] == 0 and by["Empty dir"]["directories"] == ["/Old"]
    assert r["profiles_reaching_no_device"] == 2
    assert [p["profile"] for p in r["profiles"]][:2] == ["Base", "Kiosk"]


def test_version_spread():
    os_rows = [{"tcid": 1, "name": "tc01", "os_version": "12.10.1"},
               {"tcid": 2, "name": "tc02", "os_version": "12.10.1"},
               {"tcid": 3, "name": "tc03", "os_version": "12.9.0"}]
    apps = [{"tcid": 1, "app_name": "edge", "app_version": "140.0"},
            {"tcid": 2, "app_name": "edge", "app_version": "140.0"},
            {"tcid": 3, "app_name": "edge", "app_version": "99.0"},
            {"tcid": 3, "app_name": "edge", "app_version": "139.0"},     # two versions, the higher counts
            {"tcid": 1, "app_name": "cwa", "app_version": "25.3"},
            {"tcid": 8, "app_name": "cwa", "app_version": "1.0"}]        # unknown device
    r = fo.version_spread(os_rows, apps)
    assert r["os"]["most_common"] == "12.10.1"
    assert r["os"]["on_another_version"] == {"count": 1, "devices": [{"device": "tc03", "version": "12.9.0"}]}
    assert [a["app"] for a in r["apps"]] == ["edge", "cwa"]              # several versions first
    edge, cwa = r["apps"]
    assert edge["versions"] == [{"version": "140.0", "devices": 2}, {"version": "139.0", "devices": 1}]
    assert edge["on_another_version"]["devices"] == [{"device": "tc03", "version": "139.0"}]
    assert edge["devices_holding_several_versions"] == 1
    assert cwa == {"app": "cwa", "devices": 1, "versions": [{"version": "25.3", "devices": 1}],
                   "devices_without": 2}
    assert r["apps_with_several_versions"] == 1


def test_a_tie_prefers_the_higher_version():
    rows = [{"tcid": 1, "name": "a", "os_version": "12.9.0"}, {"tcid": 2, "name": "b", "os_version": "12.10.0"}]
    assert fo.version_spread(rows, [])["os"]["most_common"] == "12.10.0"
