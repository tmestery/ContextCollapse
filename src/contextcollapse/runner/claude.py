"""Anthropic Claude Messages API runner."""

from __future__ import annotations

import os

from anthropic import Anthropic


class ClaudeRunner:
    backend = "claude"

    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 64,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError(
                "Claude backend requires --api-key or ANTHROPIC_API_KEY"
            )
        self._client = Anthropic(api_key=key)

    def complete(self, messages: list[dict[str, str]]) -> str:
        system_parts = [m["content"] for m in messages if m["role"] == "system"]
        chat = [m for m in messages if m["role"] != "system"]
        kwargs: dict = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "messages": chat,
        }
        if system_parts:
            kwargs["system"] = "\n\n".join(system_parts)
        response = self._client.messages.create(**kwargs)
        chunks: list[str] = []
        for block in response.content:
            text = getattr(block, "text", None)
            if text:
                chunks.append(text)
        return "".join(chunks).strip()
