import pytest

import decision_questions as dq


def q(name="a", type="noul", instructions="?", **kw):
    return dq.question(name, type, instructions, **kw)


def test_names_and_options_become_channel_safe():
    item = q("My Scene!", "Choice", options="empty, Small group ,crowd")
    assert item["name"] == "my_scene" and item["keys"] == ["empty", "small_group", "crowd"]
    assert item["labels"][1] == "Small group"


@pytest.mark.parametrize("kw", [
    dict(name="!!"), dict(type="essay"), dict(instructions=" "),
    dict(type="choice", options="one"), dict(type="score", options=""),
    dict(type="choice", options="a b, a-b"), dict(type="choice", options="!, b"),
    dict(threshold="high"),
])
def test_unusable_questions_are_refused(kw):
    with pytest.raises(dq.QuestionError):
        q(**kw)


def test_table():
    rows = [["name", "type", "instructions", "options", "threshold", "active", "note"],
            ["here", "noul", "Anyone there?", "", "0.6", "", "x"],
            ["", "", "", "", "", "", ""],
            ["mood", "score", "How lively?", "low, high", "", "0", ""]]
    here, mood = dq.from_rows(rows)
    assert here["threshold"] == 0.6 and here["active"] and not mood["active"]
    with pytest.raises(dq.QuestionError, match="header row"):
        dq.from_rows([["here", "noul", "Anyone?"]])


def test_validate():
    assert dq.validate([q("a"), q("b", active=0)]) == [q("a")]
    with pytest.raises(dq.QuestionError, match="no active"):
        dq.validate([q(active=False)])
    with pytest.raises(dq.QuestionError, match="two questions"):
        dq.validate([q("a"), q("A")])
    box = [q(type="box")]
    with pytest.raises(dq.QuestionError, match="Enable Images"):
        dq.validate(box, images=False, model="jev-1.16.0")
    with pytest.raises(dq.QuestionError, match="1.14"):
        dq.validate(box, images=True, model="typesafe/jev-1.13")
    assert dq.validate(box, images=True, model="jev-1.16.0")


def test_wire():
    out = dq.wire([q("n"), q("c", "choice", options="x y, z"), q("s", "score", options="low, high"),
                   q("b", "box", "The red ball")])
    assert out["n"] == {"type": "noul", "instructions": "?"}
    assert out["c"]["criteria"] == {"x_y": "x y", "z": "z"}
    assert out["s"]["criteria"] == ["low", "high"]
    assert out["b__present"]["type"] == "noul" and "criteria" not in out["b"]
    assert "b__present" not in dq.wire([q("b", "box")], presence=False)
