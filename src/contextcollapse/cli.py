"""Context Collapse CLI."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from contextcollapse import CONDITIONS, DEFAULT_LENGTHS, __version__
from contextcollapse.evaluate import run_benchmark
from contextcollapse.report.render import (
    compare_summaries,
    render_heatmap,
    write_collapse_profile,
    write_results_json,
)
from contextcollapse.runner.base import create_runner

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Context Collapse — which kinds of facts disappear first?",
)
console = Console()


def _parse_lengths(raw: str | None) -> list[int]:
    if not raw:
        return list(DEFAULT_LENGTHS)
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    return [int(p) for p in parts]


def _slug(model: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", model).strip("-").lower()


@app.callback()
def main() -> None:
    """Context Collapse benchmark toolkit."""


@app.command("version")
def version_cmd() -> None:
    """Print package version."""
    console.print(__version__)


@app.command("run")
def run_cmd(
    model: str = typer.Option(..., "--model", "-m", help="Model name"),
    backend: str = typer.Option(
        "ollama",
        "--backend",
        "-b",
        help="Runner backend: ollama | openai | claude",
    ),
    lengths: Optional[str] = typer.Option(
        None,
        "--lengths",
        "-l",
        help="Comma-separated token budgets (default: 1024,2048,4096,8192,16384)",
    ),
    seed: int = typer.Option(42, "--seed"),
    trials_per_cell: int = typer.Option(20, "--trials-per-cell"),
    conditions: Optional[str] = typer.Option(
        None,
        "--conditions",
        help="Comma-separated subset of conditions",
    ),
    base_url: Optional[str] = typer.Option(
        None,
        "--base-url",
        help="Base URL for ollama or openai-compatible servers",
    ),
    api_key: Optional[str] = typer.Option(
        None,
        "--api-key",
        help="API key for openai/claude (or set env vars)",
    ),
    out_dir: Path = typer.Option(Path("results"), "--out-dir", help="Output directory"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Skip API calls"),
    skip_heatmap: bool = typer.Option(False, "--skip-heatmap"),
    skip_closed_book: bool = typer.Option(
        False,
        "--skip-closed-book",
        help="Skip the no-document control that checks probes are not answerable from memory",
    ),
) -> None:
    """Run the Context Collapse suite and write a collapse profile."""
    length_list = _parse_lengths(lengths)
    condition_tuple = (
        tuple(c.strip() for c in conditions.split(",") if c.strip())
        if conditions
        else CONDITIONS
    )
    unknown = [c for c in condition_tuple if c not in CONDITIONS]
    if unknown:
        raise typer.BadParameter(f"Unknown conditions: {unknown}")

    runner = create_runner(
        backend=backend,
        model=model,
        base_url=base_url,
        api_key=api_key,
        dry_run=dry_run,
    )

    console.print(
        f"[bold]Context Collapse[/bold]  backend={runner.backend}  model={runner.model}"
    )
    console.print(f"lengths={length_list}  trials/cell={trials_per_cell}  seed={seed}")

    summary = run_benchmark(
        runner,
        lengths=length_list,
        seed=seed,
        trials_per_cell=trials_per_cell,
        conditions=condition_tuple,
        closed_book=not skip_closed_book,
    )

    slug = _slug(model)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{slug}.json"
    md_path = out_dir / f"{slug}.md"
    png_path = out_dir / f"{slug}.png"

    write_results_json(summary, json_path)
    write_collapse_profile(summary, md_path)
    if not skip_heatmap:
        render_heatmap(summary, png_path)

    table = Table(title="Collapse order")
    table.add_column("#")
    table.add_column("Condition")
    table.add_column("Collapse length")
    for i, condition in enumerate(summary.collapse_order, start=1):
        length = summary.collapse_length.get(condition)
        table.add_row(
            str(i),
            condition,
            str(length) if length is not None else "no collapse",
        )
    console.print(table)
    if summary.closed_book:
        cb = summary.closed_book
        console.print(
            f"Closed-book leak rate: {cb['leak_rate']:.2f} "
            f"({len(cb['leaked_probe_ids'])}/{cb['n_probes']} probes answered without the document)"
        )
    console.print(f"Wrote {json_path}")
    console.print(f"Wrote {md_path}")
    if not skip_heatmap:
        console.print(f"Wrote {png_path}")


@app.command("report")
def report_cmd(
    input_path: Path = typer.Option(..., "--input", "-i", help="Results JSON"),
    out_dir: Optional[Path] = typer.Option(None, "--out-dir"),
) -> None:
    """Rebuild Markdown + heatmap from an existing results JSON."""
    from contextcollapse.models import RunSummary

    data = json.loads(input_path.read_text(encoding="utf-8"))
    summary = RunSummary(**data)
    destination = out_dir or input_path.parent
    slug = _slug(summary.model)
    md_path = destination / f"{slug}.md"
    png_path = destination / f"{slug}.png"
    write_collapse_profile(summary, md_path)
    render_heatmap(summary, png_path)
    console.print(f"Wrote {md_path}")
    console.print(f"Wrote {png_path}")


@app.command("compare")
def compare_cmd(
    a: Path = typer.Option(..., "--a", help="First results JSON"),
    b: Path = typer.Option(..., "--b", help="Second results JSON"),
    out: Optional[Path] = typer.Option(None, "--out", help="Optional Markdown output"),
) -> None:
    """Compare collapse profiles for two models."""
    left = json.loads(a.read_text(encoding="utf-8"))
    right = json.loads(b.read_text(encoding="utf-8"))
    markdown = compare_summaries(left, right)
    console.print(markdown)
    if out:
        out.write_text(markdown, encoding="utf-8")
        console.print(f"Wrote {out}")


if __name__ == "__main__":
    app()
