from __future__ import annotations

import re
from pathlib import Path

from storyscene.brief.brief_models import ParsedBrief
from storyscene.exceptions import BriefParseError

_KNOWN = frozenset(
    {
        "format",
        "duration",
        "environment",
        "references",
        "characters",
        "actions",
        "dialogue",
        "camera",
        "lighting",
        "visual style",
        "audio notes",
        "constraints",
    }
)


def parse_markdown_brief(path: Path) -> ParsedBrief:
    if not path.is_file():
        raise BriefParseError(f"Brief not found: {path}")
    text = path.read_text(encoding="utf-8")
    sections = _regex_split_sections(text)
    title = _extract_title(text)
    fmt = _section_line(sections, "format", "3d").strip().lower()
    duration = _parse_duration(_section_body(sections, "duration", "10 seconds"))
    chars = _parse_character_lines(_section_body(sections, "characters", ""))
    actions = _bullet_lines(_section_body(sections, "actions", ""))
    unknown = {k: v for k, v in sections.items() if k not in _KNOWN}
    return ParsedBrief(
        title=title,
        scene_format=fmt,
        duration_seconds=duration,
        environment_text=_section_body(sections, "environment", "").strip(),
        lighting_text=_section_body(sections, "lighting", "").strip(),
        characters=chars,
        actions_raw=actions,
        camera_text=_section_body(sections, "camera", "").strip(),
        unknown_sections=unknown,
        source_path=str(path),
    )


def _extract_title(raw: str) -> str:
    m = re.match(r"^#\s+Scene:\s*(.+)$", raw.strip(), re.MULTILINE)
    if m:
        return m.group(1).strip()
    m2 = re.match(r"^#\s+(.+)$", raw.strip(), re.MULTILINE)
    if m2:
        return m2.group(1).strip()
    return "Untitled"


def _regex_split_sections(text: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    pattern = re.compile(r"^##\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    for i, m in enumerate(matches):
        name = m.group(1).strip().lower()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[name] = text[start:end].strip()
    return sections


def _section_body(sections: dict[str, str], key: str, default: str) -> str:
    return sections.get(key.lower(), default)


def _section_line(sections: dict[str, str], key: str, default: str) -> str:
    body = _section_body(sections, key, default)
    return body.splitlines()[0] if body else default


def _parse_duration(text: str) -> float:
    text = text.strip().lower()
    m = re.search(r"([\d.]+)\s*(second|sec|s)?", text)
    if m:
        return float(m.group(1))
    raise BriefParseError(f"Cannot parse duration from: {text!r}")


def _parse_character_lines(body: str) -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    for line in _bullet_lines(body):
        if ":" in line:
            cid, rest = line.split(":", 1)
            result.append((cid.strip(), rest.strip()))
        else:
            result.append((line.strip(), ""))
    return result


def _bullet_lines(body: str) -> list[str]:
    lines: list[str] = []
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("- "):
            lines.append(line[2:].strip())
    return lines