from pathlib import Path

from storyscene.assets.character_registry import CharacterRegistry
from storyscene.config import Settings


def test_character_add(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    settings = Settings.load()
    settings = Settings(
        blender_exe=None,
        ollama_url=settings.ollama_url,
        ollama_model=settings.ollama_model,
        ollama_enabled=False,
        default_render_engine=settings.default_render_engine,
        default_resolution_x=settings.default_resolution_x,
        default_resolution_y=settings.default_resolution_y,
        default_fps=settings.default_fps,
        assets_root=Path("assets"),
        projects_root=Path("projects"),
        output_root=Path("output"),
    )
    reg = CharacterRegistry(settings)
    photo = tmp_path / "face.jpg"
    photo.write_bytes(b"fakejpeg")
    meta = reg.add_reference("char_001", photo)
    assert meta.character_id == "char_001"
    assert len(meta.reference_paths) == 1
    assert reg.get("char_001") is not None