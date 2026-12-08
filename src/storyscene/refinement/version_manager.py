from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from storyscene.exceptions import VersionError


@dataclass
class LatestPointer:
    latest_successful_version: str | None
    latest_attempted_version: str | None
    updated_at: str

    def to_dict(self) -> dict:
        return {
            "latest_successful_version": self.latest_successful_version,
            "latest_attempted_version": self.latest_attempted_version,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def from_dict(data: dict) -> LatestPointer:
        return LatestPointer(
            latest_successful_version=data.get("latest_successful_version"),
            latest_attempted_version=data.get("latest_attempted_version"),
            updated_at=data.get("updated_at", ""),
        )


class VersionManager:
    def __init__(self, scene_output_root: Path) -> None:
        self.root = scene_output_root
        self.versions_dir = self.root / "versions"
        self.latest_path = self.root / "latest.json"

    def allocate_next_version(self) -> str:
        self.versions_dir.mkdir(parents=True, exist_ok=True)
        existing = sorted(self.versions_dir.glob("v*"))
        max_n = 0
        for p in existing:
            if p.is_dir() and p.name.startswith("v") and p.name[1:].isdigit():
                max_n = max(max_n, int(p.name[1:]))
        return f"v{max_n + 1:03d}"

    def version_dir(self, version: str) -> Path:
        return self.versions_dir / version

    def load_latest(self) -> LatestPointer:
        if not self.latest_path.is_file():
            return LatestPointer(None, None, "")
        return LatestPointer.from_dict(json.loads(self.latest_path.read_text(encoding="utf-8")))

    def mark_attempt(self, version: str) -> None:
        ptr = self.load_latest()
        ptr = LatestPointer(
            latest_successful_version=ptr.latest_successful_version,
            latest_attempted_version=version,
            updated_at=_now_iso(),
        )
        self._write_latest(ptr)

    def mark_success(self, version: str) -> None:
        ptr = LatestPointer(
            latest_successful_version=version,
            latest_attempted_version=version,
            updated_at=_now_iso(),
        )
        self._write_latest(ptr)

    def latest_success_blend(self) -> Path:
        ptr = self.load_latest()
        if not ptr.latest_successful_version:
            raise VersionError("No successful version yet")
        blend = self.version_dir(ptr.latest_successful_version) / "scene.blend"
        if not blend.is_file():
            raise VersionError(f"Missing blend for {ptr.latest_successful_version}")
        return blend

    def latest_success_manifest(self) -> Path:
        ptr = self.load_latest()
        if not ptr.latest_successful_version:
            raise VersionError("No successful version yet")
        path = self.version_dir(ptr.latest_successful_version) / "manifest.json"
        if not path.is_file():
            raise VersionError("Missing manifest for latest success")
        return path

    def _write_latest(self, ptr: LatestPointer) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.latest_path.write_text(json.dumps(ptr.to_dict(), indent=2), encoding="utf-8")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()