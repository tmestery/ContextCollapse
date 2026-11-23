"""Integrity checks for the probe set.

Every probe must have exactly one unambiguous gold answer that appears only
where the generator intends it to.
"""

from __future__ import annotations

from itertools import combinations

from contextcollapse.generate.haystack import TOPIC_FILLERS
from contextcollapse.models import Probe
from contextcollapse.score.matching import answer_in_text, count_answer, normalize_answer

MIN_LOOKALIKES = 3


def validate_probe(probe: Probe) -> list[str]:
    errors: list[str] = []
    p = probe.id

    def err(msg: str) -> None:
        errors.append(f"{p}: {msg}")

    for name in ("entity", "attribute", "value", "alt_value", "question", "statement", "alt_statement"):
        if not getattr(probe, name).strip():
            err(f"empty field '{name}'")
    if errors:
        return errors

    if probe.topic not in TOPIC_FILLERS:
        err(f"unknown topic '{probe.topic}'")

    if count_answer(probe.statement, probe.entity) != 1:
        err("statement must mention entity exactly once")
    if count_answer(probe.statement, probe.value) != 1:
        err("statement must contain value exactly once")
    if count_answer(probe.alt_statement, probe.entity) != 1:
        err("alt_statement must mention entity exactly once")
    if count_answer(probe.alt_statement, probe.alt_value) != 1:
        err("alt_statement must contain alt_value exactly once")
    if answer_in_text(probe.alt_statement, probe.value):
        err("alt_statement leaks the original value")

    if not answer_in_text(probe.question, probe.entity):
        err("question must mention entity")
    for v in (probe.value, probe.alt_value):
        if answer_in_text(probe.question, v):
            err(f"question leaks answer '{v}'")
        if answer_in_text(probe.entity, v):
            err(f"entity contains answer '{v}'")

    if len(probe.near_misses) < MIN_LOOKALIKES:
        err(f"needs at least {MIN_LOOKALIKES} lookalike facts")

    values = [probe.value, probe.alt_value] + [m.value for m in probe.near_misses]
    for a, b in combinations(values, 2):
        if normalize_answer(a) == normalize_answer(b) or answer_in_text(a, b) or answer_in_text(b, a):
            err(f"values '{a}' and '{b}' are not distinguishable")

    entities = [probe.entity] + [m.entity for m in probe.near_misses]
    for a, b in combinations(entities, 2):
        if normalize_answer(a) == normalize_answer(b) or answer_in_text(a, b) or answer_in_text(b, a):
            err(f"entities '{a}' and '{b}' overlap")

    for m in probe.near_misses:
        stmt = probe.lookalike_statement(m)
        if answer_in_text(stmt, probe.entity):
            err(f"lookalike statement for '{m.entity}' still names the probe entity")
        if answer_in_text(stmt, probe.value):
            err(f"lookalike statement for '{m.entity}' still contains the gold value")
        if not answer_in_text(stmt, m.entity) or not answer_in_text(stmt, m.value):
            err(f"lookalike statement for '{m.entity}' was not built correctly")

    return errors


def validate_probes(probes: list[Probe]) -> list[str]:
    errors: list[str] = []
    for probe in probes:
        errors.extend(validate_probe(probe))

    seen_ids: set[str] = set()
    for probe in probes:
        if probe.id in seen_ids:
            errors.append(f"{probe.id}: duplicate id")
        seen_ids.add(probe.id)

    # No probe's entity may appear in another probe's text; otherwise a
    # document for one probe could silently contain evidence about another.
    texts = {
        probe.id: " ".join(
            [probe.statement, probe.alt_statement, probe.question]
            + [probe.lookalike_statement(m) for m in probe.near_misses]
        )
        for probe in probes
    }
    for probe in probes:
        for other in probes:
            if other.id == probe.id:
                continue
            if answer_in_text(texts[other.id], probe.entity):
                errors.append(f"{probe.id}: entity '{probe.entity}' appears in probe {other.id}")
    return errors
