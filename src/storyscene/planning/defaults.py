ENVIRONMENT_PRESETS = frozenset({"simple_ground", "forest_night", "studio"})
LIGHTING_PRESETS = frozenset({"default_studio", "moonlight", "dark"})


def infer_environment_preset(text: str) -> str:
    lower = text.lower()
    if "forest" in lower and "night" in lower:
        return "forest_night"
    if "moon" in lower:
        return "moonlight"
    return "simple_ground"


def infer_lighting_preset(text: str) -> str:
    lower = text.lower()
    if "dark" in lower:
        return "dark"
    if "moon" in lower:
        return "moonlight"
    return "default_studio"