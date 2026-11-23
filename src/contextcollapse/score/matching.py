"""Answer normalization and boundary-aware matching."""

from __future__ import annotations

import re

_QUOTES_RE = re.compile(r"[\"'`“”‘’]+")
_SPACE_RE = re.compile(r"\s+")
_DIGIT_COMMA_RE = re.compile(r"(?<=\d),(?=\d)")


def normalize_answer(text: str) -> str:
    text = text.strip().lower()
    text = _QUOTES_RE.sub("", text)
    text = _DIGIT_COMMA_RE.sub("", text)
    text = _SPACE_RE.sub(" ", text)
    return text.strip().rstrip(".").strip()


def _pattern(needle: str) -> re.Pattern[str]:
    # A sentence-final period is a boundary; a decimal point is not.
    return re.compile(
        r"(?<![a-z0-9])(?<![0-9]\.)" + re.escape(needle) + r"(?![a-z0-9])(?!\.[0-9])"
    )


def count_answer(text: str, answer: str) -> int:
    needle = normalize_answer(answer)
    if not needle:
        return 0
    return len(_pattern(needle).findall(normalize_answer(text)))


def answer_in_text(text: str, answer: str) -> bool:
    return count_answer(text, answer) > 0
