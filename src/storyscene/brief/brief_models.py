from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ParsedBrief:
    title: str
    scene_format: str = "3d"
    duration_seconds: float = 10.0
    environment_text: str = ""
    lighting_text: str = ""
    characters: list[tuple[str, str]] = field(default_factory=list)
    actions_raw: list[str] = field(default_factory=list)
    camera_text: str = ""
    unknown_sections: dict[str, str] = field(default_factory=dict)
    source_path: str = ""