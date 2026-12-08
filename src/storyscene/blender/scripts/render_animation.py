"""
Render animation to MP4 inside Blender, or PNG sequence if FFmpeg output unavailable (Blender 5.3+).
Usage: blender --background scene.blend --python render_animation.py -- \
  --output-mp4 path --quality preview|final [--fps 24]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy  # type: ignore


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    p = argparse.ArgumentParser()
    p.add_argument("--output-mp4", required=True)
    p.add_argument("--quality", choices=("preview", "final"), default="preview")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--manifest-json", default="")
    return p.parse_args(argv)


def apply_quality(scene: bpy.types.Scene, quality: str) -> None:
    if quality == "final":
        scene.render.resolution_x = max(scene.render.resolution_x, 1920)
        scene.render.resolution_y = max(scene.render.resolution_y, 1080)
    else:
        if scene.render.resolution_x > 1280:
            scene.render.resolution_x = 1280
        if scene.render.resolution_y > 720:
            scene.render.resolution_y = 720

    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"

    if scene.render.engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        eevee = scene.eevee
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = 16 if quality == "preview" else 64


def ffmpeg_format_available() -> bool:
    formats = set()
    try:
        formats = {item.identifier for item in bpy.types.ImageFormatSettings.bl_rna.properties["file_format"].enum_items}
    except Exception:
        pass
    return "FFMPEG" in formats


def render_ffmpeg_mp4(scene: bpy.types.Scene, output_mp4: Path) -> bool:
    if not ffmpeg_format_available():
        return False
    try:
        scene.render.image_settings.file_format = "FFMPEG"
    except TypeError:
        return False
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = str(output_mp4.with_suffix(""))
    bpy.ops.render.render(animation=True)
    return output_mp4.is_file() or output_mp4.with_suffix("").with_suffix(".mp4").is_file()


def render_png_sequence(scene: bpy.types.Scene, frames_dir: Path) -> Path:
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(frames_dir / "frame_")
    bpy.ops.render.render(animation=True)
    return frames_dir


def write_sidecar(output_mp4: Path, payload: dict) -> None:
    sidecar = output_mp4.parent / "render_output.json"
    sidecar.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main() -> int:
    args = parse_args(sys.argv)
    output_mp4 = Path(args.output_mp4)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    apply_quality(scene, args.quality)
    if args.fps:
        scene.render.fps = args.fps

    if render_ffmpeg_mp4(scene, output_mp4):
        for candidate in (
            output_mp4,
            Path(str(output_mp4) + ".mp4"),
            output_mp4.with_suffix("").with_suffix(".mp4"),
        ):
            if candidate.is_file() and candidate != output_mp4:
                candidate.rename(output_mp4)
                break
        write_sidecar(output_mp4, {"mode": "ffmpeg", "output_mp4": str(output_mp4)})
        return 0 if output_mp4.is_file() else 1

    frames_dir = output_mp4.parent / "frames"
    render_png_sequence(scene, frames_dir)
    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        return 1
    write_sidecar(
        output_mp4,
        {
            "mode": "png_sequence",
            "frames_dir": str(frames_dir),
            "frame_pattern": "frame_*.png",
            "fps": scene.render.fps,
            "output_mp4": str(output_mp4),
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())