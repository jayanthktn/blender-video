from __future__ import annotations

import json
from pathlib import Path

from storyscene.blender.runner import run_blender_script
from storyscene.blender.script_generator import write_build_script
from storyscene.brief.markdown_parser import parse_markdown_brief
from storyscene.brief.reference_resolver import resolve_brief_project_id, scene_output_dir
from storyscene.config import Settings
from storyscene.exceptions import BlenderError
from storyscene.planning.scene_planner import brief_to_manifest
from storyscene.refinement.version_manager import VersionManager
from storyscene.schemas.scene import SceneManifest
from storyscene.utils.file_hash import sha256_file
from storyscene.utils.validation import normalize_brief_path


def generate_scene_from_brief(
    settings: Settings,
    brief_path: Path,
    manifest: SceneManifest | None = None,
) -> tuple[str, Path]:
    brief_path = normalize_brief_path(brief_path)
    brief = parse_markdown_brief(brief_path)
    if manifest is None:
        manifest = brief_to_manifest(brief, brief_path, settings)
    manifest.metadata.brief_hash = sha256_file(brief_path)
    manifest.metadata.source_brief = str(brief_path)

    project_id = resolve_brief_project_id(brief_path)
    scene_id = brief_path.stem
    out_root = scene_output_dir(settings, project_id, scene_id)
    vm = VersionManager(out_root)
    version = vm.allocate_next_version()
    vm.mark_attempt(version)
    vdir = vm.version_dir(version)
    script_path = write_build_script(manifest, vdir, Path.cwd())

    blend_path = vdir / "scene.blend"
    preview_path = vdir / "preview.png"
    log_path = vdir / "blender.log"
    assets_root = settings.assets_root.resolve()

    exit_code = run_blender_script(
        settings,
        script_path,
        [
            "--manifest",
            str(vdir / "manifest.json"),
            "--output",
            str(blend_path),
            "--preview",
            str(preview_path),
            "--assets-root",
            str(assets_root),
        ],
        log_path,
    )

    gen_meta = {
        "version": version,
        "exit_code": exit_code,
        "brief_hash": manifest.metadata.brief_hash,
        "blender_script": str(script_path),
    }
    (vdir / "generation.json").write_text(json.dumps(gen_meta, indent=2), encoding="utf-8")

    if exit_code != 0 or not blend_path.is_file():
        raise BlenderError(
            f"Blender build failed (exit {exit_code}). See {log_path}"
        )
    vm.mark_success(version)
    return version, blend_path


def load_manifest(path: Path) -> SceneManifest:
    return SceneManifest.model_validate_json(path.read_text(encoding="utf-8"))