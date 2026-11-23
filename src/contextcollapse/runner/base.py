"""Runner interface and factory."""

from __future__ import annotations

from typing import Protocol

from contextcollapse.runner.claude import ClaudeRunner
from contextcollapse.runner.ollama import OllamaRunner
from contextcollapse.runner.openai_compat import OpenAICompatRunner


class ModelRunner(Protocol):
    backend: str
    model: str

    def complete(self, messages: list[dict[str, str]]) -> str: ...


class DryRunRunner:
    backend = "dry-run"

    def __init__(self, model: str = "dry-run") -> None:
        self.model = model

    def complete(self, messages: list[dict[str, str]]) -> str:
        # Deterministic placeholder so dry-runs still exercise the pipeline.
        # Avoid digits so short numeric gold answers cannot false-match.
        user = messages[-1]["content"] if messages else ""
        return f"[dry-run] unanswered length-chars={len(user)}"


def create_runner(
    backend: str,
    model: str,
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    temperature: float = 0.0,
    max_tokens: int = 64,
    dry_run: bool = False,
) -> ModelRunner:
    if dry_run:
        return DryRunRunner(model=model)

    backend = backend.lower().strip()
    if backend == "ollama":
        return OllamaRunner(
            model=model,
            base_url=base_url or "http://localhost:11434",
            temperature=temperature,
            max_tokens=max_tokens,
        )
    if backend == "openai":
        return OpenAICompatRunner(
            model=model,
            base_url=base_url,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    if backend in {"claude", "anthropic"}:
        return ClaudeRunner(
            model=model,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    raise ValueError(
        f"Unknown backend '{backend}'. Choose: ollama, openai, claude."
    )
