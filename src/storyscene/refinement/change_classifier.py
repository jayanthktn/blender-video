"""Classify refinement instructions for incremental vs full rebuild (MVP hooks)."""

INCREMENTAL_KEYWORDS = ("lighting", "camera", "move", "closer", "darker")


def is_likely_incremental(instruction: str) -> bool:
    lower = instruction.lower()
    return any(k in lower for k in INCREMENTAL_KEYWORDS)