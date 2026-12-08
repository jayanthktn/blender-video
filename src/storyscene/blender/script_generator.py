from __future__ import annotations

import json
import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from storyscene.schemas.scene import SceneManifest

_PACKAGE_DIR = Path(__file__).resolve().parent


def write_build_script(manifest: SceneManifest, version_dir: Path, workspace: Path) -> Path:
    """Copy runtime build script and write manifest beside it."""
    version_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = version_dir / "manifest.json"
    manifest_path.write_text(
        manifest.model_dump_json(indent=2),
        encoding="utf-8",
    )
    script_src = _PACKAGE_DIR / "scripts" / "build_scene.py"
    script_dest = version_dir / "build_scene.py"
    shutil.copy2(script_src, script_dest)
    return script_dest


def render_build_script_jinja(manifest: SceneManifest, version_dir: Path) -> Path:
    """Optional Jinja path — copies static script for MVP; manifest is external JSON."""
    env = Environment(
        loader=FileSystemLoader(str(_PACKAGE_DIR / "templates")),
        autoescape=select_autoescape(),
    )
    template = env.get_template("build_scene.py.j2")
    content = template.render(manifest_json=json.dumps(manifest.model_dump(), indent=2))
    version_dir.mkdir(parents=True, exist_ok=True)
    dest = version_dir / "build_scene.py"
    dest.write_text(content, encoding="utf-8")
    manifest_path = version_dir / "manifest.json"
    manifest_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    return dest