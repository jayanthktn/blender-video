from __future__ import annotations

import copy
import re
from dataclasses import dataclass

from storyscene.refinement.refinement_parser import RefinementRequest
from storyscene.schemas.scene import LightingSpec, SceneManifest


@dataclass
class SceneDiffResult:
    manifest: SceneManifest
    incremental_safe: bool
    notes: list[str]


def apply_refinements(base: SceneManifest, refinement: RefinementRequest) -> SceneDiffResult:
    manifest = copy.deepcopy(base)
    notes: list[str] = []
    incremental_safe = True
    for instr in refinement.instructions:
        lower = instr.lower()
        if "lighting" in lower and ("dark" in lower or "darker" in lower):
            manifest.lighting = LightingSpec(preset="dark")
            notes.append("Updated lighting preset to dark")
            continue
        if "lighting" in lower and "moon" in lower:
            manifest.lighting = LightingSpec(preset="moonlight")
            notes.append("Updated lighting to moonlight")
            continue
        m = re.search(r"move\s+(\w+)\s+.*?(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)", lower)
        if m:
            cid = m.group(1)
            x, y = float(m.group(2)), float(m.group(3))
            for ch in manifest.characters:
                if ch.character_id == cid:
                    ch.position = [x, y, ch.position[2]]
                    notes.append(f"Moved {cid} to ({x}, {y})")
            continue
        m2 = re.search(r"move\s+(\w+).*?closer", lower)
        if m2:
            cid = m2.group(1)
            for ch in manifest.characters:
                if ch.character_id == cid:
                    ch.position[0] *= 0.5
                    notes.append(f"Moved {cid} closer (incremental)")
            continue
        if "camera" in lower and "close" in lower:
            if manifest.camera.shots:
                manifest.camera.shots[-1].label = "close"
            notes.append("Adjusted final camera to close")
            continue
        if "unchanged" in lower or "keep" in lower:
            notes.append(f"Acknowledged constraint: {instr}")
            continue
        incremental_safe = False
        notes.append(f"Unsupported refinement (full rebuild may be needed): {instr}")
    return SceneDiffResult(manifest=manifest, incremental_safe=incremental_safe, notes=notes)