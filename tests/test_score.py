from contextcollapse.models import Trial
from contextcollapse.score.metrics import (
    collapse_length_by_condition,
    collapse_order,
    normalize_answer,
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
    result = score_trial(_trial(), "The answer is 117.")
    assert result.correct is True
    result = score_trial(_trial(), "115")
    assert result.correct is False
    # Short gold values must not match inside larger numbers.
    result = score_trial(_trial(expected="5"), "unanswered length-chars=15234")
    assert result.correct is False
    result = score_trial(_trial(expected="5"), "5")
    assert result.correct is True


def test_contradiction_labels():
    trial = _trial(
        condition="contradiction",
        expected="117",
        metadata={"first_value": "117", "second_value": "119"},
    )
    assert score_trial(trial, "117").contradiction_label == "first"
    assert score_trial(trial, "119").contradiction_label == "second"
    both = score_trial(trial, "117 or 119")
    assert both.contradiction_label == "both"
    assert both.correct is False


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
