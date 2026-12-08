from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from shutil import copy2

from storyscene.assets.paths import characters_metadata_dir, characters_references_dir
from storyscene.config import Settings
from storyscene.exceptions import AssetError
from storyscene.utils.file_hash import sha256_file


@dataclass
class CharacterMeta:
    character_id: str
    display_name: str
    status: str
    reference_paths: list[str]
    reference_hashes: list[str]
    model_blend_path: str | None = None

    @staticmethod
    def from_dict(data: dict) -> CharacterMeta:
        return CharacterMeta(
            character_id=data["character_id"],
            display_name=data.get("display_name", data["character_id"]),
            status=data.get("status", "reference_only"),
            reference_paths=list(data.get("reference_paths", [])),
            reference_hashes=list(data.get("reference_hashes", [])),
            model_blend_path=data.get("model_blend_path"),
        )

    def to_dict(self) -> dict:
        return {
            "character_id": self.character_id,
            "display_name": self.display_name,
            "status": self.status,
            "reference_paths": self.reference_paths,
            "reference_hashes": self.reference_hashes,
            "model_blend_path": self.model_blend_path,
        }


class CharacterRegistry:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.meta_dir = characters_metadata_dir(settings)
        self.ref_dir = characters_references_dir(settings)
        self.meta_dir.mkdir(parents=True, exist_ok=True)
        self.ref_dir.mkdir(parents=True, exist_ok=True)

    def _meta_path(self, character_id: str) -> Path:
        return self.meta_dir / f"{character_id}.json"

    def add_reference(self, character_id: str, photo: Path) -> CharacterMeta:
        if not photo.is_file():
            raise AssetError(f"Photo not found: {photo}")
        dest_dir = self.ref_dir / character_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / photo.name
        copy2(photo, dest)
        assets_root = self.settings.assets_root.resolve()
        rel = str(dest.resolve().relative_to(assets_root))
        h = sha256_file(dest)
        existing = self.get(character_id)
        if existing:
            paths = list(existing.reference_paths)
            hashes = list(existing.reference_hashes)
            if rel not in paths:
                paths.append(rel)
                hashes.append(h)
            meta = CharacterMeta(
                character_id=character_id,
                display_name=existing.display_name,
                status=existing.status,
                reference_paths=paths,
                reference_hashes=hashes,
                model_blend_path=existing.model_blend_path,
            )
        else:
            meta = CharacterMeta(
                character_id=character_id,
                display_name=character_id,
                status="reference_only",
                reference_paths=[rel],
                reference_hashes=[h],
            )
        self._write(meta)
        return meta

    def set_model_blend(self, character_id: str, blend_path: Path) -> CharacterMeta:
        meta = self.get(character_id)
        if not meta:
            raise AssetError(f"Unknown character: {character_id}")
        assets_root = self.settings.assets_root.resolve()
        rel = str(blend_path.resolve().relative_to(assets_root))
        meta = CharacterMeta(
            character_id=meta.character_id,
            display_name=meta.display_name,
            status="model_ready",
            reference_paths=meta.reference_paths,
            reference_hashes=meta.reference_hashes,
            model_blend_path=rel,
        )
        self._write(meta)
        return meta

    def get(self, character_id: str) -> CharacterMeta | None:
        path = self._meta_path(character_id)
        if not path.is_file():
            return None
        return CharacterMeta.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def list_all(self) -> list[CharacterMeta]:
        items: list[CharacterMeta] = []
        for p in sorted(self.meta_dir.glob("*.json")):
            items.append(CharacterMeta.from_dict(json.loads(p.read_text(encoding="utf-8"))))
        return items

    def _write(self, meta: CharacterMeta) -> None:
        self._meta_path(meta.character_id).write_text(
            json.dumps(meta.to_dict(), indent=2),
            encoding="utf-8",
        )