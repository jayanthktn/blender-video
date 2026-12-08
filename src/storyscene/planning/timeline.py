"""Timeline helpers shared with tests (host-side mirror of Blender frame math)."""


def seconds_to_frame(seconds: float, fps: int) -> int:
    return max(1, int(round(seconds * fps)) + 1)