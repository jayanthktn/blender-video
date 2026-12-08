import json
import os
from pathlib import Path

import pytest

from storyscene.brief.markdown_parser import parse_markdown_brief
from storyscene.config import Settings
from storyscene.planning.scene_planner import brief_to_manifest
from storyscene.services.render_pipeline import render_scene_video
from storyscene.services.scene_pipeline import generate_scene_from_brief

_BRIEF = """# Scene: Anim Test

## Format
3D

## Duration
2 seconds

## Characters
- char_001: left
- char_002: right

## Actions
- char_001 walks towards char_002

## Camera
Wide shot then close-up.

## Lighting
Studio.
"""


@pytest.mark.blender
def test_generate_has_animation_and_render_mp4(tmp_path: Path, monkeypatch):
    if not os.environ.get("STORYSCENE_BLENDER_EXE"):
        pytest.skip("STORYSCENE_BLENDER_EXE not set")

    monkeypatch.chdir(tmp_path)
    brief = tmp_path / "examples" / "minimal_scene" / "scene_001.md"
    brief.parent.mkdir(parents=True)
    brief.write_text(_BRIEF, encoding="utf-8")

    base = Settings.load()
    settings = Settings(
        blender_exe=base.blender_exe,
        ollama_url=base.ollama_url,
        ollama_model=base.ollama_model,
        ollama_enabled=False,
        default_render_engine=base.default_render_engine,
        default_resolution_x=640,
        default_resolution_y=360,
        default_fps=24,
        assets_root=tmp_path / "assets",
        projects_root=tmp_path / "projects",
        output_root=tmp_path / "output",
    )

    brief_parsed = parse_markdown_brief(brief)
    manifest = brief_to_manifest(brief_parsed, brief, settings)
    manifest.duration_seconds = 2.0
    version, blend = generate_scene_from_brief(settings, brief, manifest=manifest)
    assert blend.is_file()

    data = json.loads((blend.parent / "manifest.json").read_text(encoding="utf-8"))
    assert data["characters"][0]["actions"][0]["type"] == "walk"
    assert data["characters"][0]["actions"][0].get("target") is not None

    mp4 = render_scene_video(settings, brief, quality="preview", version=version)
    assert mp4.is_file()
    assert mp4.stat().st_size > 1000