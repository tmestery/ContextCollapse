"""Context Collapse: which kinds of facts disappear first as context grows."""

__version__ = "0.1.0"

CONDITIONS = (
    "early",
    "middle",
    "late",
    "repeated",
    "contradiction",
    "near_miss",
    "distractor_heavy",
)

DEFAULT_LENGTHS = (1024, 2048, 4096, 8192, 16384)
