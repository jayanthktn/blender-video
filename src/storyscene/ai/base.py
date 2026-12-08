from __future__ import annotations

from abc import ABC, abstractmethod

from storyscene.brief.brief_models import ParsedBrief
from storyscene.schemas.scene import SceneManifest


class ScenePlannerProvider(ABC):
    @abstractmethod
    def plan_scene(self, brief: ParsedBrief, schema_hint: str) -> dict:
        """Return raw dict for SceneManifest validation."""