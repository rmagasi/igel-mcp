"""Which setting value applies on a device.

Implements the documented UMS rules for standard and priority profiles
(kb.igel.com "Summary - Prioritization of IGEL UMS Profiles"):

- A profile setting overwrites the setting configured directly on the device.
- Standard profiles: the closer to the device, the higher the priority.
  Direct assignment is closest, then the device's directory, then each
  directory above it.
- Profiles on an equal footing: the newer profile with the higher ID wins.
- Priority profiles override all standard profiles. Among them the order is
  reversed: the further away from the device, the higher the priority.
- The priority rule covers general settings and fixed instances. Free
  instances (sessions, Wi-Fi networks and other list entries) are not
  overridden, they add up.

Not covered: Shared Workplace user profiles, firmware customizations,
Universal Firmware Updates, profile variables beyond flagging them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from igel_mcp.masking import mask_setting_value


@dataclass(frozen=True)
class Assignment:
    profileid: int
    name: str
    priority_profile: bool
    distance: int          # 0 = assigned to the device, 1 = its directory, 2 = parent, ...
    via: str

    def rank(self) -> tuple[int, int, int]:
        """Higher tuple = higher priority."""
        closeness = self.distance if self.priority_profile else -self.distance
        return (1 if self.priority_profile else 0, closeness, self.profileid)


@dataclass
class SettingResult:
    classname: str
    instancenr: int
    value: Any
    source: str
    default: Any = None
    overridden: list[dict[str, Any]] = field(default_factory=list)
    variable: str | None = None

    def as_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "setting": self.classname,
            "value": mask_setting_value(self.classname, self.value),
            "source": self.source,
        }
        if self.instancenr not in (-1, None):
            out["instance"] = self.instancenr
        if self.default is not None:
            out["default"] = mask_setting_value(self.classname, self.default)
        if self.variable:
            out["variable_expression"] = self.variable
        if self.overridden:
            out["overridden"] = [
                {**o, "value": mask_setting_value(self.classname, o["value"])}
                for o in self.overridden
            ]
        return out


def order_assignments(assignments: list[Assignment]) -> list[Assignment]:
    """Profiles of a device, highest priority first. A profile assigned more than
    once (for example directly and through a directory) counts with its best rank."""
    best: dict[int, Assignment] = {}
    for a in assignments:
        if a.profileid not in best or a.rank() > best[a.profileid].rank():
            best[a.profileid] = a
    return sorted(best.values(), key=lambda a: a.rank(), reverse=True)


def effective_settings(
    assignments: list[Assignment],
    profile_settings: list[dict[str, Any]],
    device_settings: list[dict[str, Any]],
    defaults: dict[tuple[str, int], Any] | None = None,
) -> tuple[list[Assignment], list[SettingResult]]:
    """Resolve general settings and fixed instances.

    profile_settings rows: profileid, classname, instancenr, pvalue,
    variablesubstitutionactive, variableexpression. device_settings rows:
    classname, instancenr, pvalue.
    """
    defaults = defaults or {}
    ordered = order_assignments(assignments)
    position = {a.profileid: i for i, a in enumerate(ordered)}
    by_id = {a.profileid: a for a in ordered}

    candidates: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for row in profile_settings:
        if row["profileid"] not in position:
            continue
        candidates.setdefault((row["classname"], row["instancenr"]), []).append(row)
    device = {(r["classname"], r["instancenr"]): r["pvalue"] for r in device_settings}

    results: list[SettingResult] = []
    for key in sorted(set(candidates) | set(device)):
        rows = sorted(candidates.get(key, []), key=lambda r: position[r["profileid"]])
        default = defaults.get(key)
        if rows:
            win = rows[0]
            a = by_id[win["profileid"]]
            res = SettingResult(key[0], key[1], win["pvalue"],
                                f"profile {a.name} ({a.via})", default)
            if win.get("variablesubstitutionactive"):
                res.variable = win.get("variableexpression") or "active"
            for r in rows[1:]:
                o = by_id[r["profileid"]]
                res.overridden.append({"by": f"profile {o.name} ({o.via})", "value": r["pvalue"]})
            if key in device:
                res.overridden.append({"by": "device setting", "value": device[key]})
        else:
            res = SettingResult(key[0], key[1], device[key], "device setting", default)
        results.append(res)
    return ordered, results


def collect_instances(
    ordered: list[Assignment],
    profile_instance_rows: list[dict[str, Any]],
    device_instance_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Free instances from all profiles and the device. They add up, nothing is
    overridden. Rows: profileid (profiles only), instanceid, instance_class,
    classname, pvalue."""
    by_id = {a.profileid: a for a in ordered}
    groups: dict[tuple[str, int, int], dict[str, Any]] = {}
    for row in profile_instance_rows:
        a = by_id.get(row["profileid"])
        if a is None:
            continue
        key = ("profile", row["profileid"], row["instanceid"])
        g = groups.setdefault(key, {"source": f"profile {a.name} ({a.via})",
                                    "type": row["instance_class"], "settings": {}})
        g["settings"][row["classname"]] = mask_setting_value(row["classname"], row["pvalue"])
    for row in device_instance_rows:
        key = ("device", 0, row["instanceid"])
        g = groups.setdefault(key, {"source": "device setting",
                                    "type": row["instance_class"], "settings": {}})
        g["settings"][row["classname"]] = mask_setting_value(row["classname"], row["pvalue"])
    order = {a.profileid: i for i, a in enumerate(ordered)}
    return [groups[k] for k in sorted(groups, key=lambda k: (k[0] != "profile",
                                                              order.get(k[1], 99), k[2]))]
