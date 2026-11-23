"""OpenAI-compatible Chat Completions runner."""

from __future__ import annotations

import os

from openai import OpenAI


class OpenAICompatRunner:
    backend = "openai"

    def __init__(
        self,
        model: str,
        base_url: str | None = None,
        api_key: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 64,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        key = api_key or os.environ.get("OPENAI_API_KEY") or "EMPTY"
        kwargs: dict = {"api_key": key}
        if base_url:
            kwargs["base_url"] = base_url
        self._client = OpenAI(**kwargs)

    def complete(self, messages: list[dict[str, str]]) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,  # type: ignore[arg-type]
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        content = response.choices[0].message.content or ""
        return content.strip()
