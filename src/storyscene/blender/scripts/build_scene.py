"""
Blender background script — run only inside Blender.
Usage: blender --background --python build_scene.py -- --manifest path --output path [--assets-root path]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy  # type: ignore


SCENE_ROOT = "SCENE_ROOT"
COLLECTIONS = (
    "GENERATED_ENVIRONMENT",
    "GENERATED_CHARACTERS",
    "GENERATED_PROPS",
    "GENERATED_CAMERAS",
    "GENERATED_LIGHTS",
    "USER_CONTENT",
)

LABEL_TO_DIST = {"wide": 12.0, "medium": 8.0, "close": 4.0, "close-up": 4.0}


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--preview", required=True)
    p.add_argument("--assets-root", default="assets")
    p.add_argument("--incremental", choices=("true", "false"), default="true")
    return p.parse_args(argv)


def seconds_to_frame(seconds: float, fps: int) -> int:
    return max(1, int(round(seconds * fps)) + 1)


def ensure_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent:
            parent.children.link(col)
        else:
            bpy.context.scene.collection.children.link(col)
    return col


def setup_collections() -> dict[str, bpy.types.Collection]:
    root = ensure_collection(SCENE_ROOT)
    out = {SCENE_ROOT: root}
    for c in COLLECTIONS:
        out[c] = ensure_collection(c, root)
    return out


def clear_generated(cols: dict[str, bpy.types.Collection]) -> None:
    for key in (
        "GENERATED_ENVIRONMENT",
        "GENERATED_CHARACTERS",
        "GENERATED_PROPS",
        "GENERATED_CAMERAS",
        "GENERATED_LIGHTS",
    ):
        col = cols[key]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)


def tag_object(obj: bpy.types.Object, instance_id: str, role: str) -> None:
    obj["storyscene_id"] = instance_id
    obj["storyscene_role"] = role
    obj["storyscene_generated"] = True


def build_environment(data: dict, cols: dict[str, bpy.types.Collection]) -> None:
    preset = data.get("environment", {}).get("preset", "simple_ground")
    col = cols["GENERATED_ENVIRONMENT"]
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    plane = bpy.context.active_object
    plane.name = f"env_{preset}"
    tag_object(plane, f"env_{preset}", "environment")
    for o in plane.users_collection:
        o.objects.unlink(plane)
    col.objects.link(plane)


def build_lighting(data: dict, cols: dict[str, bpy.types.Collection]) -> None:
    preset = data.get("lighting", {}).get("preset", "default_studio")
    col = cols["GENERATED_LIGHTS"]
    energy = 1000
    if preset == "moonlight":
        energy = 350
    elif preset == "dark":
        energy = 120
    bpy.ops.object.light_add(type="SUN", location=(5, -5, 10))
    light = bpy.context.active_object
    light.data.energy = energy
    light.name = f"light_{preset}"
    tag_object(light, f"light_{preset}", "light")
    for o in light.users_collection:
        o.objects.unlink(light)
    col.objects.link(light)


def import_character_blend(path: Path, instance_id: str, col: bpy.types.Collection) -> bpy.types.Object | None:
    if not path.is_file():
        return None
    with bpy.data.libraries.load(str(path), link=False) as (data_from, data_to):
        data_to.objects = [name for name in data_from.objects]
    imported = []
    for obj in data_to.objects:
        if obj is not None:
            bpy.context.collection.objects.link(obj)
            imported.append(obj)
    if not imported:
        return None
    root = imported[0]
    root.name = instance_id
    tag_object(root, instance_id, "character")
    for o in list(root.users_collection):
        if o != col:
            o.objects.unlink(root)
    if root.name not in col.objects:
        col.objects.link(root)
    return root


def place_primitive_character(instance_id: str, position: list[float], col: bpy.types.Collection) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=tuple(position))
    obj = bpy.context.active_object
    obj.name = instance_id
    tag_object(obj, instance_id, "character")
    for o in obj.users_collection:
        o.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def build_characters(
    data: dict, cols: dict[str, bpy.types.Collection], assets_root: Path
) -> dict[str, bpy.types.Object]:
    col = cols["GENERATED_CHARACTERS"]
    objects: dict[str, bpy.types.Object] = {}
    for ch in data.get("characters", []):
        iid = ch["instance_id"]
        pos = ch.get("position", [0, 0, 0])
        blend_rel = ch.get("model_blend_path")
        obj = None
        if blend_rel:
            blend_path = assets_root / blend_rel
            obj = import_character_blend(blend_path, iid, col)
        if obj is None:
            obj = place_primitive_character(iid, pos, col)
        else:
            obj.location = tuple(pos)
        objects[iid] = obj
    return objects


def _keyframe_loc_rot(obj: bpy.types.Object, frame: int) -> None:
    obj.location = obj.location
    obj.rotation_euler = obj.rotation_euler
    obj.keyframe_insert(data_path="location", frame=frame)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def apply_primitive_actions(obj: bpy.types.Object, actions: list[dict], fps: int) -> None:
    if not actions:
        _keyframe_loc_rot(obj, 1)
        return

    sorted_actions = sorted(actions, key=lambda a: a.get("start_seconds", 0))
    cur = [float(obj.location[0]), float(obj.location[1]), float(obj.location[2])]
    rot_z = float(obj.rotation_euler[2])

    for action in sorted_actions:
        start_f = seconds_to_frame(float(action.get("start_seconds", 0)), fps)
        end_f = seconds_to_frame(float(action.get("end_seconds", 0)), fps)
        if end_f <= start_f:
            end_f = start_f + 1

        atype = action.get("type", "idle")
        obj.location = tuple(cur)
        obj.rotation_euler = (obj.rotation_euler[0], obj.rotation_euler[1], rot_z)
        _keyframe_loc_rot(obj, start_f)

        if atype == "walk":
            target = action.get("target")
            if target and len(target) == 3:
                end_loc = [float(target[0]), float(target[1]), float(target[2])]
            else:
                end_loc = [cur[0] + 2.0, cur[1], cur[2]]
            obj.location = tuple(end_loc)
            _keyframe_loc_rot(obj, end_f)
            cur = end_loc
        elif atype == "turn":
            rot_z += math.pi / 2
            obj.rotation_euler = (obj.rotation_euler[0], obj.rotation_euler[1], rot_z)
            _keyframe_loc_rot(obj, end_f)
        elif atype in ("idle", "stop"):
            obj.location = tuple(cur)
            _keyframe_loc_rot(obj, end_f)
        else:
            obj.location = tuple(cur)
            _keyframe_loc_rot(obj, end_f)


def apply_actions_to_characters(data: dict, character_objects: dict[str, bpy.types.Object]) -> None:
    fps = int(data.get("fps", 24))
    for ch in data.get("characters", []):
        iid = ch["instance_id"]
        obj = character_objects.get(iid)
        if obj is None:
            continue
        apply_primitive_actions(obj, ch.get("actions") or [], fps)


def shot_distance(label: str) -> float:
    return LABEL_TO_DIST.get(label.lower(), 12.0)


def create_main_camera(cols: dict[str, bpy.types.Collection], dist: float) -> bpy.types.Object:
    col = cols["GENERATED_CAMERAS"]
    bpy.ops.object.camera_add(location=(0, -dist, 2.5))
    cam = bpy.context.active_object
    cam.rotation_euler = (math.radians(80), 0, 0)
    cam.name = "main_camera"
    tag_object(cam, "main_camera", "camera")
    bpy.context.scene.camera = cam
    for o in cam.users_collection:
        o.objects.unlink(cam)
    col.objects.link(cam)
    return cam


def apply_camera_shots(cam: bpy.types.Object, shots: list[dict], fps: int) -> None:
    if not shots:
        shots = [{"label": "wide", "start_seconds": 0, "end_seconds": None}]
    tilt_x = math.radians(80)

    def set_cam_frame(frame: int, dist: float) -> None:
        cam.location = (0.0, -dist, 2.5)
        cam.rotation_euler = (tilt_x, 0.0, 0.0)
        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_euler", frame=frame)

    for shot in shots:
        label = shot.get("label", "wide")
        dist = shot_distance(label)
        start_f = seconds_to_frame(float(shot.get("start_seconds", 0)), fps)
        end_sec = shot.get("end_seconds")
        end_f = seconds_to_frame(float(end_sec), fps) if end_sec is not None else start_f
        set_cam_frame(start_f, dist)
        if end_f > start_f:
            set_cam_frame(end_f, dist)


def build_camera(data: dict, cols: dict[str, bpy.types.Collection]) -> bpy.types.Object:
    shots = data.get("camera", {}).get("shots") or [{"label": "wide"}]
    first_label = shots[0].get("label", "wide")
    cam = create_main_camera(cols, shot_distance(first_label))
    fps = int(data.get("fps", 24))
    apply_camera_shots(cam, shots, fps)
    return cam


def configure_render(data: dict) -> None:
    scene = bpy.context.scene
    res = data.get("resolution", {})
    scene.render.resolution_x = int(res.get("width", 1280))
    scene.render.resolution_y = int(res.get("height", 720))
    scene.render.fps = int(data.get("fps", 24))
    scene.frame_start = 1
    scene.frame_end = int(scene.render.fps * float(data.get("duration_seconds", 10)))
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"


def render_preview(preview_path: Path) -> None:
    scene = bpy.context.scene
    scene.render.filepath = str(preview_path.with_suffix(""))
    bpy.ops.render.render(write_still=True)


def main() -> int:
    args = parse_args(sys.argv)
    manifest_path = Path(args.manifest)
    output_path = Path(args.output)
    preview_path = Path(args.preview)
    assets_root = Path(args.assets_root).resolve()

    data = json.loads(manifest_path.read_text(encoding="utf-8"))

    bpy.ops.wm.read_homefile(use_empty=True)
    cols = setup_collections()
    clear_generated(cols)

    build_environment(data, cols)
    build_lighting(data, cols)
    character_objects = build_characters(data, cols, assets_root)
    apply_actions_to_characters(data, character_objects)
    build_camera(data, cols)
    configure_render(data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    render_preview(preview_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())