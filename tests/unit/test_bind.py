from igel_mcp.db.base import bind


def test_named_params_become_markers():
    sql, args = bind("a = :x AND d = :x", {"x": 1})
    assert sql == "a = ? AND d = ?" and args == [1, 1]


def test_list_expands():
    sql, args = bind("b IN (:ids)", {"ids": [1, 2, 3]})
    assert sql == "b IN (?, ?, ?)" and args == [1, 2, 3]


def test_empty_list_binds_one_null():
    sql, args = bind("b IN (:ids)", {"ids": []})
    assert sql == "b IN (?)" and args == [None]


def test_casts_and_strings_untouched():
    sql, args = bind("c::int = 1 AND s = ':nope'", {})
    assert args == [] and ":nope" in sql
