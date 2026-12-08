from pathlib import Path

from storyscene.brief.markdown_parser import parse_markdown_brief

SAMPLE = Path("examples/minimal_scene/scene_001.md")


def test_parse_minimal_brief():
    brief = parse_markdown_brief(SAMPLE.resolve())
    assert brief.title == "Minimal Test"
    assert brief.scene_format == "3d"
    assert brief.duration_seconds == 8
    assert len(brief.characters) == 2