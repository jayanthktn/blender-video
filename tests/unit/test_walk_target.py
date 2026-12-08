from pathlib import Path

from storyscene.brief.markdown_parser import parse_markdown_brief
from storyscene.config import Settings
from storyscene.planning.scene_planner import brief_to_manifest


def test_walk_towards_sets_target(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    brief_path = tmp_path / "scene.md"
    brief_path.write_text(
        "# Scene: T\n\n## Format\n3d\n\n## Duration\n10 seconds\n\n"
        "## Characters\n- char_001: left\n- char_002: right\n\n"
        "## Actions\n- char_001 walks towards char_002\n",
        encoding="utf-8",
    )
    settings = Settings(
        blender_exe=None,
        ollama_url="http://localhost:11434",
        ollama_model="test",
        ollama_enabled=False,
        default_render_engine="BLENDER_EEVEE_NEXT",
        default_resolution_x=1280,
        default_resolution_y=720,
        default_fps=24,
        assets_root=Path("assets"),
        projects_root=Path("projects"),
        output_root=Path("output"),
    )
    brief = parse_markdown_brief(brief_path)
    manifest = brief_to_manifest(brief, brief_path, settings)
    char1 = manifest.characters[0]
    assert char1.actions[0].type == "walk"
    assert char1.actions[0].target == manifest.characters[1].position