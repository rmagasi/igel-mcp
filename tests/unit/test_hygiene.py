from igel_mcp import hygiene
from igel_mcp.db import portable_queries, postgres_queries

DIRS = [{"dirid": 1, "name": "Lab", "memberof": -1}, {"dirid": 2, "name": "Kiosk", "memberof": 1},
        {"dirid": 3, "name": "Old", "memberof": -1}, {"dirid": 4, "name": "Plain", "memberof": -1}]
PATHS = {1: "/Lab", 2: "/Lab/Kiosk", 3: "/Old", 4: "/Plain"}


def report(**over):
    args = dict(
        profiles=[{"profileid": 10, "name": "Base"}, {"profileid": 11, "name": "Unused"},
                  {"profileid": 12, "name": "Empty"}, {"profileid": 13, "name": "Sessions only"}],
        devices=[{"tcid": 1, "name": "tc01"}, {"tcid": 2, "name": "tc02"},
                 {"tcid": 3, "name": "tc03"}, {"tcid": 4, "name": "tc04"}],
        dirs=DIRS,
        device_dirs=[{"tcid": 1, "dirid": 2}, {"tcid": 2, "dirid": 4}],
        direct_profiles=[{"tcid": 3, "profileid": 12}],
        dir_profiles=[{"dirid": 1, "profileid": 10}, {"dirid": 3, "profileid": 13}],
        profile_setting_counts=[{"profileid": 10, "n": 4}, {"profileid": 11, "n": 1}],
        profile_instance_counts=[{"profileid": 13, "n": 2}],
        app_errors=[{"device": "tc02", "app_name": "edge", "app_version": "1.2", "state": "ERROR"}],
    )
    args.update(over)
    return hygiene.build(**args, paths=PATHS)


def test_lists():
    r = report()
    assert r["profiles_assigned_nowhere"] == {"count": 1, "items": ["Unused"]}
    assert r["profiles_without_settings"] == {"count": 1, "items": ["Empty"]}
    # /Lab holds a device through /Lab/Kiosk
    assert r["directories_without_devices"]["items"] == ["/Old"]
    # tc01 inherits from /Lab, tc03 has a direct profile
    assert r["devices_without_any_profile"]["items"] == ["tc02", "tc04"]
    assert r["devices_outside_any_directory"]["items"] == ["tc03", "tc04"]
    assert r["app_installations_with_errors"]["items"][0]["app"] == "edge"
    assert r["totals"] == {"profiles": 4, "devices": 4, "device_directories": 4}


def test_cap_says_how_many_more():
    r = hygiene.build([{"profileid": i, "name": f"p{i:02d}"} for i in range(7)], [], [], [], [], [], [], [], [],
                      paths={}, max_items=3)
    assert r["profiles_assigned_nowhere"] == {"count": 7, "items": ["p00", "p01", "p02"], "more": 4}


def test_both_catalogs_hold_the_same_new_queries():
    names = ["find_profile_settings", "find_profile_instance_settings", "find_device_settings",
             "find_device_instance_settings", "fleet_profiles", "fleet_devices",
             "fleet_profile_setting_counts", "fleet_profile_instance_counts", "fleet_app_errors"]
    for module in (portable_queries, postgres_queries):
        catalog = next(v for v in vars(module).values() if isinstance(v, dict) and "fleet_dirs" in v)
        assert not [n for n in names if n not in catalog]


def test_union_branches_name_their_columns_alike():
    # Derby numbers the columns of a UNION ("1", "2") when the branches name them differently
    import re

    for name, sql in portable_queries.QUERIES.items():
        if not isinstance(sql, str) or "UNION" not in sql:
            continue
        heads = [re.split(r"\bFROM\b", part, maxsplit=1)[0] for part in re.split(r"\bUNION ALL\b|\bUNION\b", sql)]
        aliases = [re.findall(r'\bAS\s+"?(\w+)"?\s*(?:,|$)', " ".join(h.split())) for h in heads]
        assert all(a == aliases[0] for a in aliases), name
