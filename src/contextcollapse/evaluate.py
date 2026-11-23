"""End-to-end evaluation loop."""

from __future__ import annotations

from typing import Any, Callable

from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn

from contextcollapse import CONDITIONS
from contextcollapse.generate.documents import DocumentGenerator, build_prompt
from contextcollapse.models import Probe, RunSummary, TrialResult
from contextcollapse.runner.base import ModelRunner
from contextcollapse.score.matching import answer_in_text
from contextcollapse.score.metrics import (
    collapse_length_by_condition,
    collapse_order,
    compute_accuracy_grid,
    contradiction_breakdown,
    score_trial,
)

console = Console()

CLOSED_BOOK_INSTRUCTION = (
    "Answer the factual question. Reply with the shortest exact answer, "
    "or 'unknown' if you do not know."
)


def _progress() -> Progress:
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    )


def run_closed_book(runner: ModelRunner, probes: list[Probe]) -> dict[str, Any]:
    """Ask every probe question with no document.

    Probe facts are synthetic, so a model should not answer them correctly
    from memory. A nonzero leak rate means those probes are not measuring
    context use for this model.
    """
    leaked: list[str] = []
    with _progress() as progress:
        task = progress.add_task("closed-book control", total=len(probes))
        for probe in probes:
            messages = [
                {"role": "system", "content": CLOSED_BOOK_INSTRUCTION},
                {"role": "user", "content": f"Question: {probe.question}"},
            ]
            response = runner.complete(messages)
            if answer_in_text(response, probe.value) or answer_in_text(response, probe.alt_value):
                leaked.append(probe.id)
            progress.advance(task)
    return {
        "n_probes": len(probes),
        "leak_rate": len(leaked) / len(probes) if probes else 0.0,
        "leaked_probe_ids": leaked,
    }


def run_benchmark(
    runner: ModelRunner,
    *,
    lengths: list[int],
    seed: int = 42,
    trials_per_cell: int = 20,
    conditions: tuple[str, ...] | None = None,
    closed_book: bool = True,
    on_result: Callable[[TrialResult], None] | None = None,
) -> RunSummary:
    generator = DocumentGenerator(
        seed=seed,
        trials_per_cell=trials_per_cell,
        conditions=conditions or CONDITIONS,
    )
    trials = generator.generate_suite(lengths)

    closed_book_stats: dict[str, Any] = {}
    if closed_book:
        used = {t.probe_id for t in trials}
        closed_book_stats = run_closed_book(
            runner, [p for p in generator.probes if p.id in used]
        )

    results: list[TrialResult] = []
    with _progress() as progress:
        task = progress.add_task(f"{runner.backend}:{runner.model}", total=len(trials))
        for trial in trials:
            messages = build_prompt(trial.document, trial.question)
            response = runner.complete(messages)
            result = score_trial(trial, response)
            results.append(result)
            if on_result:
                on_result(result)
            progress.advance(task)

    accuracy = compute_accuracy_grid(results)
    collapse_lengths = collapse_length_by_condition(accuracy)
    return RunSummary(
        model=runner.model,
        backend=runner.backend,
        seed=seed,
        lengths=list(lengths),
        conditions=list(generator.conditions),
        trials_per_cell=trials_per_cell,
        accuracy=accuracy,
        collapse_length=collapse_lengths,
        collapse_order=collapse_order(collapse_lengths),
        contradiction_stats=contradiction_breakdown(results),
        n_trials=len(results),
        results=[r.to_dict() for r in results],
        closed_book=closed_book_stats,
    )
