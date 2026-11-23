"""End-to-end evaluation loop."""

from __future__ import annotations

from typing import Callable

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from contextcollapse import CONDITIONS
from contextcollapse.generate.documents import DocumentGenerator, build_prompt
from contextcollapse.models import RunSummary, TrialResult
from contextcollapse.runner.base import ModelRunner
from contextcollapse.score.metrics import (
    collapse_length_by_condition,
    collapse_order,
    compute_accuracy_grid,
    contradiction_breakdown,
    score_trial,
)

console = Console()


def run_benchmark(
    runner: ModelRunner,
    *,
    lengths: list[int],
    seed: int = 42,
    trials_per_cell: int = 20,
    conditions: tuple[str, ...] | None = None,
    on_result: Callable[[TrialResult], None] | None = None,
) -> RunSummary:
    generator = DocumentGenerator(
        seed=seed,
        trials_per_cell=trials_per_cell,
        conditions=conditions or CONDITIONS,
    )
    trials = generator.generate_suite(lengths)
    results: list[TrialResult] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task(
            f"{runner.backend}:{runner.model}",
            total=len(trials),
        )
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
    order = collapse_order(collapse_lengths)
    return RunSummary(
        model=runner.model,
        backend=runner.backend,
        seed=seed,
        lengths=list(lengths),
        conditions=list(generator.conditions),
        trials_per_cell=trials_per_cell,
        accuracy=accuracy,
        collapse_length=collapse_lengths,
        collapse_order=order,
        contradiction_stats=contradiction_breakdown(results),
        n_trials=len(results),
        results=[r.to_dict() for r in results],
    )
