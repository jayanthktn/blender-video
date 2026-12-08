from pathlib import Path

from storyscene.ai.planner import plan_with_fallback
from storyscene.brief.markdown_parser import parse_markdown_brief
from storyscene.config import Settings


def test_plan_without_ollama(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    brief_path = tmp_path / "scene.md"
    brief_path.write_text(
        "# Scene: T\n\n## Format\n3d\n\n## Duration\n5 seconds\n\n## Characters\n- char_001: here\n",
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
    manifest = plan_with_fallback(brief, brief_path, settings)
    assert manifest.scene_id == "scene"
    assert manifest.characters[0].character_id == "char_001"