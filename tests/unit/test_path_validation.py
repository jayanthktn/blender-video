from pathlib import Path

import pytest

from storyscene.exceptions import AssetError
from storyscene.utils.validation import normalize_brief_path, resolve_under_root


def test_resolve_under_root_blocks_escape(tmp_path: Path):
    root = tmp_path / "assets"
    root.mkdir()
    evil = tmp_path / "outside.txt"
    evil.write_text("x")
    with pytest.raises(AssetError):
        resolve_under_root(evil, root)


def test_windows_style_path_normalize(tmp_path: Path, monkeypatch):
    brief = tmp_path / "projects" / "demo" / "scene_001.md"
    brief.parent.mkdir(parents=True)
    brief.write_text("# Scene: X\n\n## Format\n3d\n\n## Duration\n5 seconds\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    norm = normalize_brief_path(Path(r"projects\demo\scene_001.md"))
    assert norm.name == "scene_001.md"