from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from storyscene.brief.markdown_parser import _bullet_lines


@dataclass
class RefinementRequest:
    instructions: list[str] = field(default_factory=list)
    source_path: str = ""


def parse_refinement(path: Path) -> RefinementRequest:
    text = path.read_text(encoding="utf-8")
    lines = _bullet_lines(text)
    if not lines:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    return RefinementRequest(instructions=lines, source_path=str(path))