import pytest

import decision_outputs as do
from decision_questions import question


def run(out, q, answers, **kw):
    out.layout([q])
    return out.apply([q], answers, **kw)[0]


def test_channels_exist_before_the_first_answer_and_hold():
    out, q = do.Outputs(), question("a", "noul", "?")
    out.layout([q])
    assert out.channels == {"a_p_yes": 0, "a_gate": 0, "a_changed": 0}
    run(out, q, {"a": {"noul": 0.9}})
    out.layout([q, question("b", "noul", "?")])
    assert out.channels["a_p_yes"] == 0.9 and out.channels["b_gate"] == 0


def test_gate_has_a_band_and_changed_lasts_one_frame():
    out, q = do.Outputs(), question("a", "noul", "?", threshold=0.5, hysteresis=0.2)
    seen = []
    for p in (0.55, 0.65, 0.45, 0.35):
        event = run(out, q, {"a": {"noul": p}})
        seen.append((event["gate"], event["changed"]))
    assert seen == [(False, False), (True, True), (True, False), (False, True)]
    assert out.channels["a_changed"] == 1 and out.clear_changed()
    assert out.channels["a_changed"] == 0 and not out.clear_changed()


def test_first_answer_is_no_change():
    assert run(do.Outputs(), question("a", "noul", "?"), {"a": {"noul": 1.0}})["changed"] is False


def test_choice():
    out, q = do.Outputs(), question("s", "choice", "?", "empty, small group")
    event = run(out, q, {"s": {"choice": "small_group", "confidence": 0.7,
                               "probabilities": {"empty": 0.2, "small_group": 0.8}}}, model="m")
    assert event["answer"] == "small group" and event["probs"] == {"empty": 0.2, "small group": 0.8}
    assert out.channels == {"s_index": 1, "s_confidence": 0.7, "s_p_empty": 0.2,
                            "s_p_small_group": 0.8, "s_changed": 0}
    assert out.rows["s"][:4] == ["s", "choice", "small group", "1.0000"]


def test_score():
    out, q = do.Outputs(), question("e", "score", "?", "low, mid, high")
    event = run(out, q, {"e": {"score": 1.5, "confidence": 0.6,
                               "probabilities": {"0": 0.1, "1": 0.3, "2": 0.6}}})
    assert event["answer"] == "high" and out.channels["e_value"] == 0.75
    assert out.channels["e_level"] == 2 and out.channels["e_p_mid"] == 0.3


def test_box_is_flipped_and_unpadded():
    out, q = do.Outputs(), question("b", "box", "?")
    # The picture fills the middle half of the height.
    answers = {"b": {"box": {"top": 0.25, "bottom": 0.5, "left": 0.1, "right": 0.3}, "confidence": 0.9},
               "b__present": {"noul": 0.9}}
    run(out, q, answers, rect=(0.0, 0.25, 1.0, 0.5))
    got = {k[2:]: round(v, 6) for k, v in out.channels.items()}
    assert (got["x0"], got["y0"], got["x1"], got["y1"]) == (0.1, 0.5, 0.3, 1.0)
    assert (got["cy"], got["h"], got["present"]) == (0.75, 0.5, 1)


def test_absent_box_holds_the_last_position():
    out, q = do.Outputs(), question("b", "box", "?")
    here = {"top": 0.0, "bottom": 0.5, "left": 0.0, "right": 0.5}
    run(out, q, {"b": {"box": here, "confidence": 0.9}, "b__present": {"noul": 0.9}})
    event = run(out, q, {"b": {"box": dict(here, right=1.0), "confidence": 0.2}, "b__present": {"noul": 0.1}})
    assert event["answer"] == "not found" and event["changed"]
    assert out.channels["b_x1"] == 0.5 and out.channels["b_present"] == 0


@pytest.mark.parametrize("answers", [{}, {"a": "x"}, {"a": {}}, {"a": {"noul": True}}])
def test_unusable_answers_change_nothing(answers):
    out, q = do.Outputs(), question("a", "noul", "?")
    run(out, q, {"a": {"noul": 0.9}})
    before = dict(out.channels)
    with pytest.raises(do.AnswerError):
        run(out, q, answers)
    assert out.channels == before


def test_new_options_drop_the_old_row():
    out = do.Outputs()
    answer = {"s": {"choice": "a", "probabilities": {"a": 1.0, "b": 0.0}}}
    run(out, question("s", "choice", "?", "a, b"), answer)
    out.layout([question("s", "choice", "?", "a, c")])
    assert out.rows == {} and "s_p_b" not in out.channels
