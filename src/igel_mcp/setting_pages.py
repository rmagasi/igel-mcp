"""Where a setting sits in the Setup: the path of its configuration page.

The UMS keeps the configuration pages of every app version as JSON in
app_confdlg_info.pagedesc: pages with a title, a parent and the settings
(paramId) they show, plus translations of the page labels. From that a
setting class like userinterface.keyboard.layout gets a readable place,
"User Interface > Input > Keyboard", the same path an admin clicks through
in the Web App or the local Setup. The label of the single setting is not
in these tables, only its page.

Observed on UMS 12.15.100, not documented by IGEL.
"""

from __future__ import annotations

import json
from typing import Any

#: parents that are no page of their own
_ROOT_TITLES = {"apps": "Apps"}


def _labels(translations: str | None) -> dict[str, str]:
    """English label per nlsResourceId."""
    try:
        data = json.loads(translations) if translations else {}
    except ValueError:
        return {}
    out: dict[str, str] = {}
    if isinstance(data, dict):
        for key, langs in data.items():
            if isinstance(langs, dict) and isinstance(langs.get("en"), str) and langs["en"].strip():
                out[key] = langs["en"].strip()
    return out


def locations(pagedesc: str | None, translations: str | None = None) -> dict[str, str]:
    """Page path per setting class, for one app version. Empty when the text
    is no page description."""
    try:
        pages = json.loads(pagedesc) if pagedesc else {}
    except ValueError:
        return {}
    if not isinstance(pages, dict):
        return {}
    labels = _labels(translations)

    def title(page: dict[str, Any]) -> str:
        return (labels.get(str(page.get("nlsResourceId") or "")) or str(page.get("title") or "")).strip()

    def path(page_id: Any, seen: tuple = ()) -> list[str]:
        page = pages.get(page_id)
        if not isinstance(page, dict) or page_id in seen:
            return []
        parent = page.get("parentId")
        if parent in pages:
            head = path(parent, seen + (page_id,))
        else:
            head = [_ROOT_TITLES[parent]] if parent in _ROOT_TITLES else []
        own = title(page)
        if own == "TRANSLATION_MISSING":      # the root page of the base system
            own = ""
        return head + ([own] if own and (not head or head[-1] != own) else [])

    out: dict[str, str] = {}

    def walk(node: Any, where: str) -> None:
        if isinstance(node, dict):
            param = node.get("paramId")
            if isinstance(param, str) and param and where:
                out.setdefault(param, where)
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value, where)
        elif isinstance(node, list):
            for value in node:
                walk(value, where)

    for page_id, page in pages.items():
        if isinstance(page, dict):
            walk(page.get("elements"), " > ".join(path(page_id)))
    return out
