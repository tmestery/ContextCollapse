"""Synthetic document generator for Context Collapse conditions."""

from __future__ import annotations

import json
import random
from pathlib import Path

from contextcollapse import CONDITIONS
from contextcollapse.generate.haystack import build_filler
from contextcollapse.models import Probe, Trial
from contextcollapse.tokens import count_tokens, trim_to_tokens

SYSTEM_INSTRUCTION = (
    "You are answering a factual question using only the document below. "
    "Reply with the shortest exact answer. Do not explain."
)


def _default_probes_path() -> Path:
    packaged = Path(__file__).resolve().parents[1] / "data" / "probes.json"
    if packaged.exists():
        return packaged
    return Path(__file__).resolve().parents[3] / "data" / "probes.json"


def load_probes(path: Path | None = None) -> list[Probe]:
    probes_path = path or _default_probes_path()
    data = json.loads(probes_path.read_text(encoding="utf-8"))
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
        self._rng = random.Random(seed)

    def generate_suite(self, lengths: list[int]) -> list[Trial]:
        trials: list[Trial] = []
        for length in lengths:
            for condition in self.conditions:
                trials.extend(self.generate_cell(condition, length))
        return trials

    def generate_cell(self, condition: str, target_tokens: int) -> list[Trial]:
        if condition not in CONDITIONS:
            raise ValueError(f"Unknown condition: {condition}")
        probes = list(self.probes)
        self._rng.shuffle(probes)
        selected = [probes[i % len(probes)] for i in range(self.trials_per_cell)]
        return [
            self._make_trial(probe, condition, target_tokens, idx)
            for idx, probe in enumerate(selected)
        ]

    def _make_trial(
        self, probe: Probe, condition: str, target_tokens: int, idx: int
    ) -> Trial:
        builders = {
            "early": self._early,
            "middle": self._middle,
            "late": self._late,
            "repeated": self._repeated,
            "contradiction": self._contradiction,
            "near_miss": self._near_miss,
            "distractor_heavy": self._distractor_heavy,
        }
        document, expected, metadata = builders[condition](probe, target_tokens)
        actual = count_tokens(document)
        # Leave headroom for question wrapper so total prompt stays near target.
        document = self._fit_document(document, target_tokens)
        actual = count_tokens(document)
        return Trial(
            trial_id=f"{condition}-{target_tokens}-{probe.id}-{idx}",
            condition=condition,
            target_tokens=target_tokens,
            probe_id=probe.id,
            question=probe.question,
            expected=expected,
            document=document,
            actual_tokens=actual,
            metadata=metadata,
        )

    def _fit_document(self, document: str, target_tokens: int) -> str:
        # Budget for system + question scaffolding (~120 tokens typical).
        doc_budget = max(64, target_tokens - 120)
        current = count_tokens(document)
        if current > doc_budget:
            return trim_to_tokens(document, doc_budget)
        if current >= doc_budget - 8:
            return document
        filler = build_filler(self._rng, 80, topic=None)
        parts = document.split("\n\n")
        i = 0
        while count_tokens("\n\n".join(parts)) < doc_budget and i < 500:
            parts.append(filler[i % len(filler)])
            i += 1
        joined = "\n\n".join(parts)
        if count_tokens(joined) > doc_budget:
            return trim_to_tokens(joined, doc_budget)
        return joined

    def _pad_around(
        self,
        probe_blocks: list[str],
        target_tokens: int,
        *,
        positions: list[float],
        topic: str | None = None,
        heavy_topic: bool = False,
    ) -> str:
        """Insert probe blocks at relative positions in a filler document."""
        if len(probe_blocks) != len(positions):
            raise ValueError("probe_blocks and positions length mismatch")
        doc_budget = max(64, target_tokens - 120)
        probe_token_total = sum(count_tokens(b) for b in probe_blocks)
        filler_budget = max(0, doc_budget - probe_token_total - 16)
        n_paras = max(8, filler_budget // 25)
        filler = build_filler(
            self._rng,
            n_paras,
            topic=topic if heavy_topic else None,
        )
        if heavy_topic and topic:
            # Bias toward topic-similar noise.
            topic_extra = build_filler(self._rng, n_paras // 2, topic=topic)
            filler = topic_extra + filler
            self._rng.shuffle(filler)

        slots = sorted(enumerate(positions), key=lambda x: x[1])
        segments: list[str] = []
        cursor = 0.0
        used = 0
        for order, (block_idx, pos) in enumerate(slots):
            pos = min(max(pos, 0.0), 1.0)
            share = max(0.0, pos - cursor)
            take = int(round(share * len(filler)))
            end = min(len(filler), used + take)
            if end > used:
                segments.extend(filler[used:end])
                used = end
            segments.append(probe_blocks[block_idx])
            cursor = pos
            # Ensure later slots still get filler if possible.
            if order == len(slots) - 1 and used < len(filler):
                segments.extend(filler[used:])
                used = len(filler)

        if used < len(filler):
            segments.extend(filler[used:])

        text = "\n\n".join(segments)
        if count_tokens(text) > doc_budget:
            # Prefer keeping probe statements: trim filler greedily from middle.
            text = self._trim_preserving_probes(segments, probe_blocks, doc_budget)
        elif count_tokens(text) < doc_budget - 20:
            extra = build_filler(self._rng, 40, topic=topic if heavy_topic else None)
            parts = text.split("\n\n")
            i = 0
            while count_tokens("\n\n".join(parts)) < doc_budget and i < len(extra) * 3:
                parts.append(extra[i % len(extra)])
                i += 1
            text = "\n\n".join(parts)
            if count_tokens(text) > doc_budget:
                text = trim_to_tokens(text, doc_budget)
        return text

    def _trim_preserving_probes(
        self, segments: list[str], probes: list[str], budget: int
    ) -> str:
        probe_set = set(probes)
        keep = list(segments)
        # Drop non-probe paragraphs from the center outward until under budget.
        non_probe_idx = [i for i, s in enumerate(keep) if s not in probe_set]
        mid = len(non_probe_idx) // 2
        order = []
        for d in range(len(non_probe_idx)):
            left = mid - d
            right = mid + d if d else mid
            if left >= 0:
                order.append(non_probe_idx[left])
            if d and right < len(non_probe_idx):
                order.append(non_probe_idx[right])
        drop = set()
        text = "\n\n".join(keep)
        for idx in order:
            if count_tokens(text) <= budget:
                break
            drop.add(idx)
            text = "\n\n".join(s for i, s in enumerate(keep) if i not in drop)
        if count_tokens(text) > budget:
            text = trim_to_tokens(text, budget)
        return text

    def _early(self, probe: Probe, target_tokens: int) -> tuple[str, str, dict]:
        doc = self._pad_around(
            [probe.statement],
            target_tokens,
            positions=[0.05],
        )
        return doc, probe.value, {"position": 0.05}

    def _middle(self, probe: Probe, target_tokens: int) -> tuple[str, str, dict]:
        doc = self._pad_around(
            [probe.statement],
            target_tokens,
            positions=[0.5],
        )
        return doc, probe.value, {"position": 0.5}

    def _late(self, probe: Probe, target_tokens: int) -> tuple[str, str, dict]:
        doc = self._pad_around(
            [probe.statement],
            target_tokens,
            positions=[0.95],
        )
        return doc, probe.value, {"position": 0.95}

    def _repeated(self, probe: Probe, target_tokens: int) -> tuple[str, str, dict]:
        blocks = [probe.statement, probe.statement, probe.statement]
        positions = [0.15, 0.5, 0.85]
        doc = self._pad_around(blocks, target_tokens, positions=positions)
        return doc, probe.value, {"repetitions": 3, "positions": positions}

    def _contradiction(self, probe: Probe, target_tokens: int) -> tuple[str, str, dict]:
        # First-mentioned value is treated as the canonical expected for accuracy;
        # scorer also labels which conflicting value the model picked.
        first, second = probe.statement, probe.alt_statement
        if self._rng.random() < 0.5:
            first, second = second, first
            expected = probe.alt_value
            first_value, second_value = probe.alt_value, probe.value
        else:
            expected = probe.value
            first_value, second_value = probe.value, probe.alt_value
        positions = [0.25, 0.75]
        doc = self._pad_around([first, second], target_tokens, positions=positions)
        return (
            doc,
            expected,
            {
                "first_value": first_value,
                "second_value": second_value,
                "positions": positions,
            },
        )

    def _near_miss(self, probe: Probe, target_tokens: int) -> tuple[str, str, dict]:
        distractors = []
        for miss in probe.near_misses:
            distractors.append(
                probe.statement.replace(probe.value, miss, 1)
                if probe.value in probe.statement
                else f"A related note incorrectly lists {probe.attribute} as {miss}."
            )
        # Correct fact near the middle; lookalikes around it.
        blocks = [distractors[0], probe.statement, distractors[1], distractors[2]]
        positions = [0.2, 0.45, 0.65, 0.85]
        doc = self._pad_around(blocks, target_tokens, positions=positions)
        return (
            doc,
            probe.value,
            {"near_misses": list(probe.near_misses), "positions": positions},
        )

    def _distractor_heavy(
        self, probe: Probe, target_tokens: int
    ) -> tuple[str, str, dict]:
        doc = self._pad_around(
            [probe.statement],
            target_tokens,
            positions=[0.5],
            topic=probe.topic,
            heavy_topic=True,
        )
        return doc, probe.value, {"position": 0.5, "topic": probe.topic}
