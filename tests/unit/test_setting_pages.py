import json

from igel_mcp.setting_pages import locations

PAGES = {
    "root": {"id": "root", "title": "TRANSLATION_MISSING", "childrenIds": ["ui"], "elements": []},
    "ui": {"id": "ui", "title": "UI", "nlsResourceId": "n.ui", "parentId": "root", "elements": []},
    "ui.input": {"id": "ui.input", "title": "Input", "parentId": "ui", "elements": []},
    "input.keyboard": {
        "id": "input.keyboard", "title": "Keyboard", "parentId": "ui.input",
        "elements": [{"type": "group", "elements": [{"paramId": "userinterface.keyboard.layout"}]},
                     {"paramId": "userinterface.keyboard.numlock"}],
    },
}


def test_path_follows_the_parents_and_uses_the_english_label():
    found = locations(json.dumps(PAGES), json.dumps({"n.ui": {"de": "Oberfläche", "en": "User Interface"}}))
    assert found["userinterface.keyboard.layout"] == "User Interface > Input > Keyboard"
    assert found["userinterface.keyboard.numlock"] == "User Interface > Input > Keyboard"


def test_title_is_used_without_translations():
    assert locations(json.dumps(PAGES))["userinterface.keyboard.layout"] == "UI > Input > Keyboard"


def test_app_pages_start_under_apps():
    pages = {"root": {"title": "Edge Browser", "parentId": "apps", "elements": []},
             "g": {"title": "Global Settings", "parentId": "root",
                   "elements": [{"paramId": "app.edge.mimetype.default_browser"}]}}
    assert locations(json.dumps(pages)) == {
        "app.edge.mimetype.default_browser": "Apps > Edge Browser > Global Settings"}


def test_broken_text_and_parent_loops_give_no_error():
    assert locations("not json") == {}
    assert locations(None) == {}
    assert locations("[1, 2]") == {}
    loop = {"a": {"title": "A", "parentId": "b", "elements": [{"paramId": "x.y"}]},
            "b": {"title": "B", "parentId": "a", "elements": []}}
    assert locations(json.dumps(loop))["x.y"] == "B > A"
    assert locations(json.dumps(PAGES), "broken")["userinterface.keyboard.layout"] == "UI > Input > Keyboard"
