from __future__ import annotations

import json
import shutil
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from storyscene import __version__
from storyscene.ai.planner import plan_with_fallback
from storyscene.assets.character_registry import CharacterRegistry
from storyscene.blender.executable import discover_blender_exe
from storyscene.blender.runner import open_blend_in_gui, probe_blender_background
from storyscene.brief.markdown_parser import parse_markdown_brief
from storyscene.brief.reference_resolver import resolve_brief_project_id, scene_output_dir
from storyscene.config import get_settings
from storyscene.exceptions import StorySceneError
from storyscene.logging_config import setup_logging
from storyscene.refinement.refinement_parser import parse_refinement
from storyscene.refinement.scene_diff import apply_refinements
from storyscene.refinement.version_manager import VersionManager
from storyscene.schemas.scene import SceneManifest
from storyscene.services.render_pipeline import render_scene_video
from storyscene.services.scene_pipeline import generate_scene_from_brief, load_manifest
from storyscene.utils.validation import normalize_brief_path

app = typer.Typer(name="storyscene", help="StoryScene AI — Blender scene generator")
console = Console()


@app.callback()
def main_callback() -> None:
    setup_logging()


@app.command("doctor")
def doctor() -> None:
    settings = get_settings()
    table = Table(title="StoryScene doctor")
    table.add_column("Check")
    table.add_column("Status")

    py_ok = True
    table.add_row("Python", f"OK ({Path.cwd()})")

    try:
        exe = discover_blender_exe(settings)
        table.add_row("Blender exe", f"OK ({exe})")
        version_out = probe_blender_background(settings)
        first_line = version_out.splitlines()[0] if version_out else "unknown"
        table.add_row("Blender background", f"OK ({first_line})")
    except StorySceneError as e:
        py_ok = False
        table.add_row("Blender", f"FAIL — {e}")

    out = settings.output_root.resolve()
    out.mkdir(parents=True, exist_ok=True)
    test = out / ".write_test"
    try:
        test.write_text("ok", encoding="utf-8")
        test.unlink()
        table.add_row("Output writable", str(out))
    except OSError:
        py_ok = False
        table.add_row("Output writable", "FAIL")

    if settings.ollama_enabled:
        import httpx

        try:
            with httpx.Client(timeout=5.0) as client:
                r = client.get(f"{settings.ollama_url.rstrip('/')}/api/tags")
            ok = r.status_code == 200
            table.add_row("Ollama", "OK" if ok else f"HTTP {r.status_code}")
        except Exception as e:
            table.add_row("Ollama", f"FAIL — {e}")
    else:
        table.add_row("Ollama", "disabled")

    from storyscene.rendering.ffmpeg import ffmpeg_available

    if ffmpeg_available():
        table.add_row("Video render", "Blender PNG sequence + FFmpeg (imageio-ffmpeg or PATH)")
    else:
        table.add_row(
            "Video render",
            "Install FFmpeg on PATH or imageio-ffmpeg for MP4 on Blender 5.3+",
        )

    console.print(table)
    if not py_ok:
        raise typer.Exit(1)


@app.command("init")
def init_project(project_name: str) -> None:
    settings = get_settings()
    root = settings.projects_root / project_name
    scenes = root / "scenes"
    scenes.mkdir(parents=True, exist_ok=True)
    template = Path("templates/project/scene_template.md")
    dest = scenes / "scene_001.md"
    if template.is_file():
        shutil.copy2(template, dest)
    else:
        dest.write_text(
            "# Scene: First Scene\n\n## Format\n3D\n\n## Duration\n10 seconds\n\n"
            "## Characters\n- char_001: center stage\n",
            encoding="utf-8",
        )
    (root / "project.yaml").write_text(f"name: {project_name}\n", encoding="utf-8")
    console.print(f"Created project at {root}")


character_app = typer.Typer(help="Character registry")
app.add_typer(character_app, name="character")


@character_app.command("add")
def character_add(character_id: str, photo: Path = typer.Option(..., "--photo")) -> None:
    settings = get_settings()
    reg = CharacterRegistry(settings)
    meta = reg.add_reference(character_id, photo.resolve())
    console.print(f"Registered {meta.character_id} ({meta.status})")


@character_app.command("list")
def character_list() -> None:
    settings = get_settings()
    reg = CharacterRegistry(settings)
    for m in reg.list_all():
        console.print(f"{m.character_id}: {m.status} refs={len(m.reference_paths)}")


scene_app = typer.Typer(help="Scene operations")
app.add_typer(scene_app, name="scene")


@scene_app.command("plan")
def scene_plan(brief_md_path: Path) -> None:
    settings = get_settings()
    path = normalize_brief_path(brief_md_path)
    brief = parse_markdown_brief(path)
    manifest = plan_with_fallback(brief, path, settings)
    out = path.with_suffix(".manifest.json")
    out.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    console.print(f"Wrote {out}")


@scene_app.command("generate")
def scene_generate(brief_md_path: Path) -> None:
    settings = get_settings()
    path = normalize_brief_path(brief_md_path)
    brief = parse_markdown_brief(path)
    manifest = plan_with_fallback(brief, path, settings)
    version, blend = generate_scene_from_brief(settings, path, manifest=manifest)
    console.print(f"Generated {version}: {blend}")


@scene_app.command("refine")
def scene_refine(
    brief_md_path: Path,
    instructions: Path = typer.Option(..., "--instructions"),
) -> None:
    settings = get_settings()
    path = normalize_brief_path(brief_md_path)
    project_id = resolve_brief_project_id(path)
    scene_id = path.stem
    out_root = scene_output_dir(settings, project_id, scene_id)
    vm = VersionManager(out_root)
    base = load_manifest(vm.latest_success_manifest())
    refinement = parse_refinement(instructions.resolve())
    diff = apply_refinements(base, refinement)
    for note in diff.notes:
        console.print(f"[dim]{note}[/dim]")
    if not diff.incremental_safe:
        console.print(
            "[yellow]Some refinements are not incrementally safe; "
            "regenerating from updated manifest.[/yellow]"
        )
    version, blend = generate_scene_from_brief(settings, path, manifest=diff.manifest)
    console.print(f"Refined {version}: {blend}")


@scene_app.command("open")
def scene_open(brief_md_path: Path) -> None:
    settings = get_settings()
    path = normalize_brief_path(brief_md_path)
    project_id = resolve_brief_project_id(path)
    scene_id = path.stem
    vm = VersionManager(scene_output_dir(settings, project_id, scene_id))
    blend = vm.latest_success_blend()
    open_blend_in_gui(settings, blend)


@scene_app.command("validate")
def scene_validate(manifest_json_path: Path) -> None:
    path = manifest_json_path.resolve()
    SceneManifest.model_validate_json(path.read_text(encoding="utf-8"))
    console.print(f"Valid manifest: {path}")


@app.command("render")
def render_video(
    brief_md_path: Path,
    quality: str = typer.Option("preview", "--quality", help="preview or final"),
    version: str | None = typer.Option(None, "--version", help="e.g. v003"),
) -> None:
    settings = get_settings()
    path = normalize_brief_path(brief_md_path)
    mp4 = render_scene_video(settings, path, quality=quality, version=version)
    console.print(f"Rendered video: {mp4}")


@app.command()
def version() -> None:
    console.print(__version__)