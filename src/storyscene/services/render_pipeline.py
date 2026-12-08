from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from storyscene.blender.runner import run_blender_script
from storyscene.brief.reference_resolver import resolve_brief_project_id, scene_output_dir
from storyscene.config import Settings
from storyscene.exceptions import BlenderError
from storyscene.refinement.version_manager import VersionManager
from storyscene.rendering import final_render, preview as preview_render
from storyscene.rendering.ffmpeg import assemble_mp4_from_png_sequence
from storyscene.utils.validation import normalize_brief_path

_SCRIPT_DIR = Path(__file__).resolve().parent.parent / "blender" / "scripts"
_RENDER_SCRIPT = _SCRIPT_DIR / "render_animation.py"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def render_scene_video(
    settings: Settings,
    brief_path: Path,
    quality: str = "preview",
    version: str | None = None,
) -> Path:
    if quality not in ("preview", "final"):
        raise BlenderError(f"Unknown quality: {quality}")

    brief_path = normalize_brief_path(brief_path)
    project_id = resolve_brief_project_id(brief_path)
    scene_id = brief_path.stem
    out_root = scene_output_dir(settings, project_id, scene_id)
    vm = VersionManager(out_root)
    ptr = vm.load_latest()
    ver = version or ptr.latest_successful_version
    if not ver:
        raise BlenderError("No successful scene version to render")

    vdir = vm.version_dir(ver)
    blend_path = vdir / "scene.blend"
    if not blend_path.is_file():
        raise BlenderError(f"Missing scene.blend for {ver}")

    output_name = (
        preview_render.OUTPUT_NAME if quality == "preview" else final_render.OUTPUT_NAME
    )
    output_mp4 = vdir / output_name
    log_path = vdir / "render.log"

    sidecar_path = vdir / "render_output.json"
    if not output_mp4.is_file() and sidecar_path.is_file():
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        if sidecar.get("mode") == "png_sequence":
            frames_dir = Path(sidecar["frames_dir"])
            if frames_dir.is_dir() and list(frames_dir.glob("frame_*.png")):
                try:
                    assemble_mp4_from_png_sequence(
                        frames_dir,
                        output_mp4,
                        int(sidecar.get("fps", settings.default_fps)),
                        log_path=vdir / "ffmpeg.log",
                    )
                    meta = {
                        "version": ver,
                        "quality": quality,
                        "output_mp4": str(output_mp4),
                        "mode": "png_sequence",
                        "ffmpeg_assembly": True,
                        "rendered_at": _now_iso(),
                    }
                    (vdir / "render.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
                    return output_mp4
                except BlenderError:
                    pass

    script_dest = vdir / "render_animation.py"
    shutil.copy2(_RENDER_SCRIPT, script_dest)

    manifest_path = vdir / "manifest.json"
    fps = settings.default_fps
    if manifest_path.is_file():
        try:
            fps = int(json.loads(manifest_path.read_text(encoding="utf-8")).get("fps", fps))
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    exit_code = run_blender_script(
        settings,
        script_dest,
        [
            "--output-mp4",
            str(output_mp4),
            "--quality",
            quality,
            "--fps",
            str(fps),
        ],
        log_path,
        blend_file=blend_path,
    )

    render_meta = {
        "version": ver,
        "quality": quality,
        "output_mp4": str(output_mp4),
        "exit_code": exit_code,
        "rendered_at": _now_iso(),
    }
    if not output_mp4.is_file():
        stem = output_name.replace(".mp4", "")
        for candidate in vdir.glob("*.mp4"):
            if candidate.stem == stem or candidate.name.startswith(stem):
                if candidate.resolve() != output_mp4.resolve():
                    candidate.rename(output_mp4)
                break

    sidecar_path = vdir / "render_output.json"
    if not output_mp4.is_file() and sidecar_path.is_file():
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        if sidecar.get("mode") == "png_sequence":
            frames_dir = Path(sidecar["frames_dir"])
            ff_log = vdir / "ffmpeg.log"
            assemble_mp4_from_png_sequence(
                frames_dir,
                output_mp4,
                int(sidecar.get("fps", fps)),
                log_path=ff_log,
            )
            render_meta["ffmpeg_assembly"] = True
            render_meta["mode"] = "png_sequence"

    if exit_code != 0 or not output_mp4.is_file() or output_mp4.stat().st_size == 0:
        raise BlenderError(f"Video render failed (exit {exit_code}). See {log_path}")

    (vdir / "render.json").write_text(json.dumps(render_meta, indent=2), encoding="utf-8")
    return output_mp4