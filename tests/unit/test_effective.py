from igel_mcp.effective import Assignment, collect_instances, effective_settings, order_assignments
from igel_mcp.masking import MASK

BASE = Assignment(95, "Base", False, 2, "directory Lab")
OFFICE = Assignment(100, "Test-Office", False, 1, "directory Office")
DIRECT = Assignment(101, "Test-Direct", False, 0, "device")
TIE1 = Assignment(102, "Test-Tie-1", False, 1, "directory Test")
TIE2 = Assignment(103, "Test-Tie-2", False, 1, "directory Test")
PRIO_TOP = Assignment(200, "Prio-Top", True, 2, "directory Lab")
PRIO_NEAR = Assignment(201, "Prio-Near", True, 0, "device")

IND = "userinterface.vncserver.indicatorposition"


def ps(pid, value, cls=IND, nr=-1, var=0):
    return {"profileid": pid, "classname": cls, "instancenr": nr, "pvalue": value,
            "variablesubstitutionactive": var, "variableexpression": None}


def test_direct_beats_directory_beats_parent():
    ordered, res = effective_settings(
        [BASE, OFFICE, DIRECT],
        [ps(95, "<top-left>"), ps(100, "<top-right>"), ps(101, "<bottom-left>")], [])
    assert [a.name for a in ordered] == ["Test-Direct", "Test-Office", "Base"]
    r = res[0]
    assert r.value == "<bottom-left>" and r.source.startswith("profile Test-Direct")
    assert [o["by"].split(" (")[0] for o in r.overridden] == ["profile Test-Office", "profile Base"]


def test_same_level_higher_id_wins():
    _, res = effective_settings([BASE, TIE1, TIE2],
                                [ps(95, "<top-left>"), ps(102, "<bottom-left>"),
                                 ps(103, "<bottom-right>")], [])
    assert res[0].value == "<bottom-right>"


def test_profile_beats_device_setting_and_device_kept_otherwise():
    kb = "userinterface.keyboard.layout"
    _, res = effective_settings(
        [TIE2], [ps(103, "<de>", cls=kb)],
        [{"classname": kb, "instancenr": -1, "pvalue": "<de_CH>"},
         {"classname": "x.drivers.currentdriver", "instancenr": -1, "pvalue": "<vmware>"}])
    by = {r.classname: r for r in res}
    assert by[kb].value == "<de>" and by[kb].overridden[-1]["by"] == "device setting"
    assert by["x.drivers.currentdriver"].source == "device setting"


def test_priority_profiles_win_and_reverse_order():
    ordered, res = effective_settings(
        [DIRECT, PRIO_TOP, PRIO_NEAR],
        [ps(101, "<a>"), ps(200, "<far>"), ps(201, "<near>")], [])
    assert [a.name for a in ordered] == ["Prio-Top", "Prio-Near", "Test-Direct"]
    assert res[0].value == "<far>"


def test_profile_assigned_twice_counts_with_best_rank():
    again = Assignment(95, "Base", False, 0, "device")
    ordered = order_assignments([BASE, again, OFFICE])
    assert ordered[0].via == "device" and len(ordered) == 2


def test_secret_setting_masked_also_in_overridden():
    pw = "network.interfaces.wirelesslan.device0.wpa.crypt_password"
    _, res = effective_settings([BASE, OFFICE], [ps(95, "<001abc>", cls=pw),
                                                 ps(100, "<001def>", cls=pw)], [])
    d = res[0].as_dict()
    assert d["value"] == MASK and d["overridden"][0]["value"] == MASK


def test_free_instances_add_up():
    ordered = order_assignments([BASE, OFFICE])
    rows = [
        {"profileid": 95, "instanceid": 1, "instance_class": "sessions.xterm%",
         "classname": "sessions.xterm%.name", "pvalue": "<Terminal>"},
        {"profileid": 100, "instanceid": 7, "instance_class": "sessions.xterm%",
         "classname": "sessions.xterm%.name", "pvalue": "<Terminal 2>"},
    ]
    inst = collect_instances(ordered, rows, [])
    assert [i["source"].split(" (")[0] for i in inst] == ["profile Test-Office", "profile Base"]
