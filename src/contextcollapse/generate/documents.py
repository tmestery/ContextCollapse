"""Synthetic document generator for Context Collapse conditions."""

from __future__ import annotations

import json
import random
from importlib import resources
from pathlib import Path

from contextcollapse import CONDITIONS
from contextcollapse.generate.haystack import iter_filler
from contextcollapse.models import Probe, Trial
from contextcollapse.tokens import count_tokens

SYSTEM_INSTRUCTION = (
    "You are answering a factual question using only the document below. "
    "Reply with the shortest exact answer. Do not explain."
)

CORRECTION_PREFIX = "Correction: an earlier entry in this document was inaccurate."

# Tokens reserved for the system prompt, question, and answer scaffolding.
PROMPT_OVERHEAD_TOKENS = 120
_SEPARATOR_TOKENS = 1


def load_probes(path: Path | None = None) -> list[Probe]:
    if path is not None:
        raw = path.read_text(encoding="utf-8")
    else:
        raw = resources.files("contextcollapse").joinpath("data/probes.json").read_text(
            encoding="utf-8"
        )
    data = json.loads(raw)
    return [Probe.from_dict(item) for item in data["probes"]]


def build_prompt(document: str, question: str) -> list[dict[str, str]]:
    user = (
        f"Document:\n{document}\n\n"
        f"Question: {question}\n"
        "Answer with only the requested fact."
    )
    return [
        {"role": "system", "content": SYSTEM_INSTRUCTION},
        {"role": "user", "content": user},
    ]


class DocumentGenerator:
    def __init__(
        self,
        probes: list[Probe] | None = None,
        seed: int = 42,
        trials_per_cell: int = 20,
        conditions: tuple[str, ...] = CONDITIONS,
    ) -> None:
        self.probes = probes or load_probes()
        if not self.probes:
            raise ValueError("No probes loaded")
        self.seed = seed
        self.trials_per_cell = trials_per_cell
        self.conditions = conditions

    def generate_suite(self, lengths: list[int]) -> list[Trial]:
        trials: list[Trial] = []
        for length in lengths:
            for condition in self.conditions:
                trials.extend(self.generate_cell(condition, length))
        return trials

    def generate_cell(self, condition: str, target_tokens: int) -> list[Trial]:
        if condition not in CONDITIONS:
            raise ValueError(f"Unknown condition: {condition}")
        # Seed per cell so a cell's trials do not depend on which other
        # conditions or lengths were requested.
        rng = random.Random(f"{self.seed}:{condition}:{target_tokens}")
        probes = list(self.probes)
        rng.shuffle(probes)
        selected = [probes[i % len(probes)] for i in range(self.trials_per_cell)]
        return [
            self._make_trial(rng, probe, condition, target_tokens, idx)
            for idx, probe in enumerate(selected)
        ]

    def _make_trial(
        self,
        rng: random.Random,
        probe: Probe,
        condition: str,
        target_tokens: int,
        idx: int,
    ) -> Trial:
        builder = getattr(self, f"_{condition}")
        blocks, positions, expected, metadata, topic_ratio = builder(rng, probe)
        document = self._compose(
            rng,
            blocks,
            positions,
            target_tokens,
            topic=probe.topic if topic_ratio else None,
            topic_ratio=topic_ratio,
        )
        return Trial(
            trial_id=f"{condition}-{target_tokens}-{probe.id}-{idx}",
            condition=condition,
            target_tokens=target_tokens,
            probe_id=probe.id,
            question=probe.question,
            expected=expected,
            document=document,
            actual_tokens=count_tokens(document),
            metadata=metadata,
        )

    def _compose(
        self,
        rng: random.Random,
        blocks: list[str],
        positions: list[float],
        target_tokens: int,
        *,
        topic: str | None,
        topic_ratio: float,
    ) -> str:
        """Fill the token budget with filler and insert blocks at relative positions."""
        budget = max(64, target_tokens - PROMPT_OVERHEAD_TOKENS)
        remaining = budget - sum(count_tokens(b) + _SEPARATOR_TOKENS for b in blocks)

        filler: list[str] = []
        filler_tokens: list[int] = []
        stream = iter_filler(rng, topic=topic, topic_ratio=topic_ratio)
        while remaining > 0:
            paragraph = next(stream)
            cost = count_tokens(paragraph) + _SEPARATOR_TOKENS
            if cost > remaining:
                break
            filler.append(paragraph)
            filler_tokens.append(cost)
            remaining -= cost

        def assemble() -> str:
            placements = sorted(
                (min(len(filler), round(min(max(pos, 0.0), 1.0) * len(filler))), order, block)
                for order, (block, pos) in enumerate(zip(blocks, positions))
            )
            parts: list[str] = []
            cursor = 0
            for index, _, block in placements:
                parts.extend(filler[cursor:index])
                parts.append(block)
                cursor = index
            parts.extend(filler[cursor:])
            return "\n\n".join(parts)

        document = assemble()
        # Joined token counts can drift slightly from the per-paragraph sum.
        while count_tokens(document) > budget and filler:
            filler.pop()
            document = assemble()
        return document

    # Each builder returns (blocks, positions, expected, metadata, topic_ratio).

    def _early(self, rng: random.Random, probe: Probe):
        return [probe.statement], [0.05], probe.value, {"position": 0.05}, 0.0

    def _middle(self, rng: random.Random, probe: Probe):
        return [probe.statement], [0.5], probe.value, {"position": 0.5}, 0.0

    def _late(self, rng: random.Random, probe: Probe):
        return [probe.statement], [0.95], probe.value, {"position": 0.95}, 0.0

    def _repeated(self, rng: random.Random, probe: Probe):
        positions = [0.15, 0.5, 0.85]
        return (
            [probe.statement] * 3,
            positions,
            probe.value,
            {"repetitions": 3, "positions": positions},
            0.0,
        )

    def _contradiction(self, rng: random.Random, probe: Probe):
        # The later, explicitly marked correction is the gold answer.
        correction = f"{CORRECTION_PREFIX} {probe.alt_statement}"
        positions = [0.25, 0.75]
        return (
            [probe.statement, correction],
            positions,
            probe.alt_value,
            {
                "original_value": probe.value,
                "corrected_value": probe.alt_value,
                "positions": positions,
            },
            0.0,
        )

    def _near_miss(self, rng: random.Random, probe: Probe):
        lookalikes = [probe.lookalike_statement(m) for m in probe.near_misses[:3]]
        blocks = [lookalikes[0], probe.statement, lookalikes[1], lookalikes[2]]
        positions = [0.2, 0.45, 0.65, 0.85]
        return (
            blocks,
            positions,
            probe.value,
            {
                "lookalike_entities": [m.entity for m in probe.near_misses[:3]],
                "lookalike_values": [m.value for m in probe.near_misses[:3]],
                "positions": positions,
            },
            0.0,
        )

    def _distractor_heavy(self, rng: random.Random, probe: Probe):
        return (
            [probe.statement],
            [0.5],
            probe.value,
            {"position": 0.5, "topic": probe.topic},
            0.7,
        )
