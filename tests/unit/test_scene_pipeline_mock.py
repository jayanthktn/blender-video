from pathlib import Path
from unittest.mock import patch

import pytest

from storyscene.config import Settings
from storyscene.services.scene_pipeline import generate_scene_from_brief


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        blender_exe="C:/fake/blender.exe",
        ollama_url="http://localhost:11434",
        ollama_model="test",
        ollama_enabled=False,
        default_render_engine="BLENDER_EEVEE_NEXT",
        default_resolution_x=1280,
        default_resolution_y=720,
        default_fps=24,
        assets_root=tmp_path / "assets",
        projects_root=tmp_path / "projects",
        output_root=tmp_path / "output",
    )


def test_generate_calls_blender_and_writes_latest(tmp_path: Path, settings: Settings, monkeypatch):
    monkeypatch.chdir(tmp_path)
    brief = tmp_path / "examples" / "minimal_scene" / "scene_001.md"
    brief.parent.mkdir(parents=True)
    brief.write_text(
        "# Scene: T\n\n## Format\n3d\n\n## Duration\n5 seconds\n\n## Characters\n- char_001: left\n",
        encoding="utf-8",
    )

    def fake_run(settings, script_path, script_args, log_path, blend_file=None):
        output = None
        preview = None
        for i, arg in enumerate(script_args):
            if arg == "--output" and i + 1 < len(script_args):
                output = Path(script_args[i + 1])
            if arg == "--preview" and i + 1 < len(script_args):
                preview = Path(script_args[i + 1])
        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(b"blend")
        if preview:
            preview.parent.mkdir(parents=True, exist_ok=True)
            preview.write_bytes(b"png")
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("ok", encoding="utf-8")
        return 0

    with patch("storyscene.services.scene_pipeline.run_blender_script", side_effect=fake_run):
        version, blend = generate_scene_from_brief(settings, brief)

    assert version == "v001"
    assert blend.is_file()
    latest = tmp_path / "output" / "minimal_scene" / "scene_001" / "latest.json"
    assert latest.is_file()