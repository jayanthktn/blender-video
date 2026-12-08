from pathlib import Path
from unittest.mock import patch

import pytest

from storyscene.config import Settings
from storyscene.exceptions import BlenderError
from storyscene.refinement.version_manager import VersionManager
from storyscene.services.render_pipeline import render_scene_video


def test_render_requires_blend(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    brief = tmp_path / "examples" / "minimal_scene" / "scene_001.md"
    brief.parent.mkdir(parents=True)
    brief.write_text("# Scene: T\n\n## Format\n3d\n\n## Duration\n5 seconds\n", encoding="utf-8")
    settings = Settings(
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
    vm = VersionManager(tmp_path / "output" / "minimal_scene" / "scene_001")
    vm.mark_success("v001")
    with pytest.raises(BlenderError):
        render_scene_video(settings, brief, quality="preview")


def test_render_mock_subprocess(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    brief = tmp_path / "examples" / "minimal_scene" / "scene_001.md"
    brief.parent.mkdir(parents=True)
    brief.write_text("# Scene: T\n\n## Format\n3d\n\n## Duration\n5 seconds\n", encoding="utf-8")
    settings = Settings(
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
    root = tmp_path / "output" / "minimal_scene" / "scene_001"
    vm = VersionManager(root)
    vdir = vm.version_dir("v001")
    vdir.mkdir(parents=True)
    (vdir / "scene.blend").write_bytes(b"blend")
    vm.mark_success("v001")

    def fake_run(settings, script_path, script_args, log_path, blend_file=None):
        mp4 = None
        for i, arg in enumerate(script_args):
            if arg == "--output-mp4" and i + 1 < len(script_args):
                mp4 = Path(script_args[i + 1])
        if mp4:
            mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42")
        log_path.write_text("ok", encoding="utf-8")
        return 0

    with patch("storyscene.services.render_pipeline.run_blender_script", side_effect=fake_run):
        out = render_scene_video(settings, brief, quality="preview")

    assert out.name == "preview.mp4"
    assert (vdir / "render.json").is_file()