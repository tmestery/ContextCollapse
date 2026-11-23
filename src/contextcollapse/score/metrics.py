"""Exact-match scoring and collapse-order metrics."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from contextcollapse.models import Trial, TrialResult

_PUNCT_RE = re.compile(r"[\"'`]+")
_SPACE_RE = re.compile(r"\s+")


def normalize_answer(text: str) -> str:
    text = text.strip().lower()
    text = _PUNCT_RE.sub("", text)
    text = text.rstrip(".")
    text = _SPACE_RE.sub(" ", text)
    return text.strip()


def _contains_normalized(haystack: str, needle: str) -> bool:
    """Match expected answers without counting digits inside larger numbers."""
    if not needle:
        return False
    h = normalize_answer(haystack)
    n = normalize_answer(needle)
    if not n:
        return False
    if h == n:
        return True
    # Prefer first-line exact-ish answers from terse models.
    first = h.split("\n", 1)[0].strip()
    if first == n or first.startswith(n + " ") or first.endswith(" " + n):
        return True
    pattern = r"(?:^|[^a-z0-9.])" + re.escape(n) + r"(?:$|[^a-z0-9.])"
    return re.search(pattern, h) is not None


def score_trial(trial: Trial, response: str) -> TrialResult:
    expected = trial.expected
    correct = _contains_normalized(response, expected)

    contradiction_label = None
    if trial.condition == "contradiction":
        first = str(trial.metadata.get("first_value", ""))
        second = str(trial.metadata.get("second_value", ""))
        hit_first = _contains_normalized(response, first)
        hit_second = _contains_normalized(response, second)
        conflict_words = ("conflict", "contradict", "disagree", "both", "unclear")
        mentions_conflict = any(w in response.lower() for w in conflict_words)
        if hit_first and hit_second:
            contradiction_label = "both"
        elif mentions_conflict:
            contradiction_label = "conflict_acknowledged"
        elif hit_first:
            contradiction_label = "first"
        elif hit_second:
            contradiction_label = "second"
        else:
            contradiction_label = "neither"
        # Accuracy: matching the first-mentioned (canonical expected) value.
        correct = hit_first and not hit_second

    return TrialResult(
        trial_id=trial.trial_id,
        condition=trial.condition,
        target_tokens=trial.target_tokens,
        probe_id=trial.probe_id,
        question=trial.question,
        expected=expected,
        response=response,
        correct=correct,
        actual_tokens=trial.actual_tokens,
        metadata=dict(trial.metadata),
        contradiction_label=contradiction_label,
    )


def compute_accuracy_grid(
    results: list[TrialResult],
) -> dict[str, dict[str, float]]:
    buckets: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    for r in results:
        buckets[r.condition][str(r.target_tokens)].append(r.correct)
    grid: dict[str, dict[str, float]] = {}
    for condition, lengths in buckets.items():
        grid[condition] = {
            length: (sum(vals) / len(vals) if vals else 0.0)
            for length, vals in sorted(lengths.items(), key=lambda x: int(x[0]))
        }
    return grid


def collapse_length_by_condition(
    accuracy: dict[str, dict[str, float]],
    *,
    absolute_floor: float = 0.5,
) -> dict[str, int | None]:
    """Smallest length where accuracy falls below 50% of the shortest-length score.

    Falls back to absolute_floor when the baseline is already low.
    Returns None if the condition never collapses within tested lengths.
    """
    out: dict[str, int | None] = {}
    for condition, length_scores in accuracy.items():
        items = sorted(((int(k), v) for k, v in length_scores.items()), key=lambda x: x[0])
        if not items:
            out[condition] = None
            continue
        baseline = items[0][1]
        threshold = max(absolute_floor * 0.5, baseline * 0.5) if baseline > 0 else absolute_floor
        collapsed: int | None = None
        for length, score in items:
            if score < threshold:
                collapsed = length
                break
        out[condition] = collapsed
    return out


def collapse_order(collapse_lengths: dict[str, int | None]) -> list[str]:
    """Rank conditions by which dies first (smaller collapse length first).

    Conditions that never collapse are ranked last (stable by name).
    """

    def sort_key(item: tuple[str, int | None]) -> tuple[int, int, str]:
        condition, length = item
        if length is None:
            return (1, 10**12, condition)
        return (0, length, condition)

    return [c for c, _ in sorted(collapse_lengths.items(), key=sort_key)]


def contradiction_breakdown(results: list[TrialResult]) -> dict[str, Any]:
    by_length: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    totals: dict[str, int] = defaultdict(int)
    for r in results:
        if r.condition != "contradiction" or not r.contradiction_label:
            continue
        key = str(r.target_tokens)
        by_length[key][r.contradiction_label] += 1
        totals[r.contradiction_label] += 1
    return {
        "totals": dict(totals),
        "by_length": {k: dict(v) for k, v in sorted(by_length.items(), key=lambda x: int(x[0]))},
    }
