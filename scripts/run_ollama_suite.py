#!/usr/bin/env python3
"""Sequentially run Context Collapse on local Ollama models."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
LOGS = ROOT / "logs"
PYTHON = ROOT / ".venv" / "bin" / "python"

MODELS = [
    "llama3.2:1b",
    "llama3.2:3b",
    "phi4-mini",
    "qwen3:4b",
    "qwen3:8b",
    "qwen3.5:9b",
    "gemma3:4b",
    "gemma4:e4b",
    "gemma4:31b",  # available fallback if e4b/gemma3 need newer Ollama
]


def slug(model: str) -> str:
    return model.replace(":", "-").replace("/", "-")


def have_model(model: str) -> bool:
    return (
        subprocess.run(
            ["ollama", "show", model],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
    )


def wait_for_model(model: str, timeout_s: int = 1800) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if have_model(model):
            return True
        print(f"[wait] {model}", flush=True)
        time.sleep(30)
    return False


def main() -> int:
    RESULTS.mkdir(exist_ok=True)
    LOGS.mkdir(exist_ok=True)
    env = {
        **dict(**{k: v for k, v in __import__("os").environ.items()}),
        "PYTHONPATH": str(ROOT / "src"),
        "PYTHONUNBUFFERED": "1",
    }

    for model in MODELS:
        out = RESULTS / f"{slug(model)}.json"
        log = LOGS / f"{slug(model)}.log"
        if out.exists():
            print(f"[skip] {model}", flush=True)
            continue
        if not wait_for_model(model):
            print(f"[missing] {model}", flush=True)
            continue
        print(f"[start] {model} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}", flush=True)
        with log.open("w", encoding="utf-8") as fh:
            proc = subprocess.run(
                [
                    str(PYTHON),
                    "-m",
                    "contextcollapse.cli",
                    "run",
                    "--backend",
                    "ollama",
                    "--model",
                    model,
                    "--out-dir",
                    str(RESULTS),
                ],
                cwd=ROOT,
                env=env,
                stdout=fh,
                stderr=subprocess.STDOUT,
                check=False,
            )
        status = "done" if proc.returncode == 0 else "fail"
        print(
            f"[{status}] {model} rc={proc.returncode} "
            f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
            flush=True,
        )
    print(f"[suite complete] {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
