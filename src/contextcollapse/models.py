"""Shared data models for probes, trials, and results."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class LookalikeFact:
    """Same attribute, different (similarly named) entity."""

    entity: str
    value: str


@dataclass(frozen=True)
class Probe:
    id: str
    entity: str
    attribute: str
    value: str
    alt_value: str
    near_misses: tuple[LookalikeFact, ...]
    question: str
    statement: str
    alt_statement: str
    topic: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Probe:
        return cls(
            id=data["id"],
            entity=data["entity"],
            attribute=data["attribute"],
            value=data["value"],
            alt_value=data["alt_value"],
            near_misses=tuple(
                LookalikeFact(entity=m["entity"], value=m["value"])
                for m in data["near_misses"]
            ),
            question=data["question"],
            statement=data["statement"],
            alt_statement=data["alt_statement"],
            topic=data["topic"],
        )

    def lookalike_statement(self, fact: LookalikeFact) -> str:
        return self.statement.replace(self.value, fact.value, 1).replace(
            self.entity, fact.entity, 1
        )


@dataclass
class Trial:
    trial_id: str
    condition: str
    target_tokens: int
    probe_id: str
    question: str
    expected: str
    document: str
    actual_tokens: int
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TrialResult:
    trial_id: str
    condition: str
    target_tokens: int
    probe_id: str
    question: str
    expected: str
    response: str
    correct: bool
    actual_tokens: int
    metadata: dict[str, Any] = field(default_factory=dict)
    contradiction_label: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RunSummary:
    model: str
    backend: str
    seed: int
    lengths: list[int]
    conditions: list[str]
    trials_per_cell: int
    accuracy: dict[str, dict[str, float]]
    collapse_length: dict[str, int | None]
    collapse_order: list[str]
    contradiction_stats: dict[str, Any]
    n_trials: int
    results: list[dict[str, Any]] = field(default_factory=list)
    closed_book: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
