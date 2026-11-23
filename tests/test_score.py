from contextcollapse.models import Trial
from contextcollapse.score.matching import answer_in_text, normalize_answer
from contextcollapse.score.metrics import (
    collapse_length_by_condition,
    collapse_order,
    score_trial,
)


def _trial(**kwargs) -> Trial:
    base = dict(
        trial_id="t1",
        condition="early",
        target_tokens=1024,
        probe_id="p",
        question="Q?",
        expected="117",
        document="doc",
        actual_tokens=100,
        metadata={},
    )
    base.update(kwargs)
    return Trial(**base)


def test_normalize_and_match():
    assert normalize_answer('  "Indigo". ') == "indigo"
    assert score_trial(_trial(), "The answer is 117.").correct is True
    assert score_trial(_trial(), "117. It is stated early on.").correct is True
    assert score_trial(_trial(), "115").correct is False
    # Short gold values must not match inside larger numbers.
    assert score_trial(_trial(expected="5"), "unanswered length-chars=15234").correct is False
    assert score_trial(_trial(expected="5"), "5").correct is True


def test_decimal_and_comma_matching():
    assert answer_in_text("18.5 volts", "18.5")
    assert not answer_in_text("118.5 volts", "18.5")
    assert not answer_in_text("18.55", "18.5")
    assert not answer_in_text("6.5", "5")
    assert answer_in_text("It holds 58400 volumes.", "58,400")
    assert answer_in_text("Version 4.7.2.", "4.7.2")
    assert not answer_in_text("Version 4.7.21", "4.7.2")


def test_contradiction_labels():
    trial = _trial(
        condition="contradiction",
        expected="123",
        metadata={"original_value": "117", "corrected_value": "123"},
    )
    corrected = score_trial(trial, "123")
    assert corrected.contradiction_label == "corrected"
    assert corrected.correct is True
    original = score_trial(trial, "117")
    assert original.contradiction_label == "original"
    assert original.correct is False
    both = score_trial(trial, "117 or 123")
    assert both.contradiction_label == "both"
    assert both.correct is False
    assert score_trial(trial, "The values conflict.").contradiction_label == "conflict_acknowledged"


def test_near_miss_hedging_is_wrong():
    trial = _trial(
        condition="near_miss",
        expected="117",
        metadata={"lookalike_values": ["115", "118", "121"]},
    )
    assert score_trial(trial, "117").correct is True
    assert score_trial(trial, "117 or 118").correct is False


def test_collapse_order():
    accuracy = {
        "early": {"1024": 1.0, "2048": 0.9, "4096": 0.8},
        "middle": {"1024": 0.9, "2048": 0.2, "4096": 0.1},
        "late": {"1024": 1.0, "2048": 1.0, "4096": 0.95},
    }
    lengths = collapse_length_by_condition(accuracy)
    assert lengths["middle"] == 2048
    assert lengths["early"] is None
    order = collapse_order(lengths)
    assert order[0] == "middle"
    assert order[-1] in {"early", "late"}
