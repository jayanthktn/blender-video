from __future__ import annotations

import json

import httpx

from storyscene.ai.base import ScenePlannerProvider
from storyscene.brief.brief_models import ParsedBrief
from storyscene.config import Settings
from storyscene.exceptions import StorySceneError


class OllamaPlannerProvider(ScenePlannerProvider):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def plan_scene(self, brief: ParsedBrief, schema_hint: str) -> dict:
        prompt = (
            "Convert this scene brief into JSON matching the StoryScene manifest schema. "
            "Output JSON only, no code.\n\n"
            f"Schema summary:\n{schema_hint}\n\n"
            f"Title: {brief.title}\n"
            f"Format: {brief.scene_format}\n"
            f"Duration: {brief.duration_seconds}\n"
            f"Environment: {brief.environment_text}\n"
            f"Characters: {brief.characters}\n"
            f"Actions: {brief.actions_raw}\n"
            f"Camera: {brief.camera_text}\n"
        )
        url = f"{self.settings.ollama_url.rstrip('/')}/api/generate"
        payload = {
            "model": self.settings.ollama_model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        try:
            with httpx.Client(timeout=120.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                body = resp.json()
        except httpx.HTTPError as e:
            raise StorySceneError(f"Ollama request failed: {e}") from e
        raw = body.get("response", "")
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            raise StorySceneError("Ollama returned invalid JSON") from e