"""JSON, Markdown, and heatmap reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from contextcollapse.models import RunSummary


def write_results_json(summary: RunSummary, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(summary.to_dict(), indent=2), encoding="utf-8")


def render_heatmap(summary: RunSummary, path: Path) -> None:
    import matplotlib.pyplot as plt
    import numpy as np

    conditions = summary.conditions
    lengths = [str(x) for x in summary.lengths]
    matrix = np.zeros((len(conditions), len(lengths)))
    for i, condition in enumerate(conditions):
        row = summary.accuracy.get(condition, {})
        for j, length in enumerate(lengths):
            matrix[i, j] = row.get(length, 0.0)

    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    im = ax.imshow(matrix, aspect="auto", vmin=0.0, vmax=1.0, cmap="magma")
    ax.set_xticks(range(len(lengths)))
    ax.set_xticklabels([f"{int(x)//1024}K" if int(x) >= 1024 else x for x in lengths])
    ax.set_yticks(range(len(conditions)))
    ax.set_yticklabels(conditions)
    ax.set_xlabel("Context length")
    ax.set_ylabel("Condition")
    ax.set_title(f"Context Collapse — {summary.model}")
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(
                j,
                i,
                f"{matrix[i, j]:.2f}",
                ha="center",
                va="center",
                color="white" if matrix[i, j] < 0.55 else "black",
                fontsize=8,
            )
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="Accuracy")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def write_collapse_profile(summary: RunSummary, path: Path) -> None:
    lines = [
        f"# Collapse Profile: `{summary.model}`",
        "",
        f"- Backend: `{summary.backend}`",
        f"- Seed: `{summary.seed}`",
        f"- Trials per cell: `{summary.trials_per_cell}`",
        f"- Total trials: `{summary.n_trials}`",
        "",
        "## Collapse order",
        "",
        "_Dies first → dies last (or never within tested lengths)._",
        "",
    ]
    for rank, condition in enumerate(summary.collapse_order, start=1):
        length = summary.collapse_length.get(condition)
        label = f"{length} tokens" if length is not None else "no collapse"
        lines.append(f"{rank}. **{condition}** — {label}")

    lines.extend(["", "## Accuracy grid", ""])
    header = "| condition | " + " | ".join(str(l) for l in summary.lengths) + " |"
    sep = "| --- | " + " | ".join("---" for _ in summary.lengths) + " |"
    lines.extend([header, sep])
    for condition in summary.conditions:
        row = summary.accuracy.get(condition, {})
        cells = [
            f"{row.get(str(length), 0.0):.2f}" for length in summary.lengths
        ]
        lines.append(f"| {condition} | " + " | ".join(cells) + " |")

    if summary.contradiction_stats.get("totals"):
        lines.extend(["", "## Contradiction labels", ""])
        for label, count in sorted(summary.contradiction_stats["totals"].items()):
            lines.append(f"- `{label}`: {count}")

    if summary.closed_book:
        cb = summary.closed_book
        lines.extend(
            [
                "",
                "## Closed-book control",
                "",
                f"Probe questions asked with no document: "
                f"{len(cb.get('leaked_probe_ids', []))}/{cb.get('n_probes', 0)} answered correctly "
                f"(leak rate {cb.get('leak_rate', 0.0):.2f}).",
            ]
        )
        if cb.get("leaked_probe_ids"):
            lines.append(
                "Leaked probes may reflect guessing or memorization: "
                + ", ".join(f"`{p}`" for p in cb["leaked_probe_ids"])
            )

    lines.extend(
        [
            "",
            "## How to read this",
            "",
            "Context Collapse measures which *kinds* of facts degrade first as context grows,",
            "not just overall long-context accuracy.",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def compare_summaries(a: dict[str, Any], b: dict[str, Any]) -> str:
    a_order = a.get("collapse_order", [])
    b_order = b.get("collapse_order", [])
    lines = [
        f"# Compare: `{a.get('model')}` vs `{b.get('model')}`",
        "",
        "## Collapse order",
        "",
        f"- **A ({a.get('model')})**: {', '.join(a_order)}",
        f"- **B ({b.get('model')})**: {', '.join(b_order)}",
        "",
        "## Accuracy delta (B − A)",
        "",
    ]
    conditions = a.get("conditions") or sorted(
        set(a.get("accuracy", {})) | set(b.get("accuracy", {}))
    )
    lengths = a.get("lengths") or []
    if lengths:
        header = "| condition | " + " | ".join(str(l) for l in lengths) + " |"
        sep = "| --- | " + " | ".join("---" for _ in lengths) + " |"
        lines.extend([header, sep])
        for condition in conditions:
            cells = []
            for length in lengths:
                av = a.get("accuracy", {}).get(condition, {}).get(str(length), 0.0)
                bv = b.get("accuracy", {}).get(condition, {}).get(str(length), 0.0)
                cells.append(f"{bv - av:+.2f}")
            lines.append(f"| {condition} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"
