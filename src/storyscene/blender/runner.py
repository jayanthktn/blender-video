from __future__ import annotations

from pathlib import Path

from storyscene.blender.executable import discover_blender_exe
from storyscene.config import Settings
from storyscene.exceptions import BlenderError
from storyscene.utils.subprocess_utils import run_command


def probe_blender_background(settings: Settings, log_path: Path | None = None) -> str:
    exe = discover_blender_exe(settings)
    result = run_command(
        [str(exe), "--background", "--version"],
        log_path=log_path,
        timeout=120,
    )
    if result.returncode != 0:
        raise BlenderError(f"Blender background probe failed (exit {result.returncode})")
    return (result.stdout or "").strip()


def run_blender_script(
    settings: Settings,
    script_path: Path,
    script_args: list[str],
    log_path: Path,
    *,
    blend_file: Path | None = None,
) -> int:
    exe = discover_blender_exe(settings)
    argv = [str(exe), "--background"]
    if blend_file:
        argv.append(str(blend_file))
    argv.extend(["--python", str(script_path), "--"])
    argv.extend(script_args)
    timeout = 3600 if blend_file else 600
    result = run_command(argv, log_path=log_path, timeout=timeout)
    return result.returncode


def open_blend_in_gui(settings: Settings, blend_path: Path) -> int:
    exe = discover_blender_exe(settings)
    result = run_command([str(exe), str(blend_path)], timeout=None)
    return result.returncode