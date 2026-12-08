from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from storyscene.exceptions import BlenderError


def resolve_ffmpeg_exe() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def ffmpeg_available() -> bool:
    return resolve_ffmpeg_exe() is not None


def assemble_mp4_from_png_sequence(
    frames_dir: Path,
    output_mp4: Path,
    fps: int,
    *,
    log_path: Path | None = None,
) -> None:
    exe = resolve_ffmpeg_exe()
    if not exe:
        raise BlenderError(
            "Blender could not write MP4 directly (FFMPEG format unavailable). "
            "Install FFmpeg on PATH or add the imageio-ffmpeg package, then re-run storyscene render."
        )
    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        raise BlenderError(f"No frames found in {frames_dir}")

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    argv = [
        exe,
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / "frame_%04d.png"),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        str(output_mp4),
    ]
    result = subprocess.run(
        argv,
        capture_output=True,
        text=True,
        check=False,
    )
    if log_path:
        log_path.write_text((result.stdout or "") + (result.stderr or ""), encoding="utf-8")
    if result.returncode != 0 or not output_mp4.is_file():
        raise BlenderError(f"FFmpeg assembly failed (exit {result.returncode})")