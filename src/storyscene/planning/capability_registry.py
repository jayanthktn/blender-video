"""Which manifest action types are supported per asset kind."""

PRIMITIVE_KEYFRAME_ACTIONS = frozenset({"idle", "walk", "turn", "stop"})
RIGGED_ONLY_ACTIONS = frozenset({"run", "point", "wave", "talk", "expression"})


def supports_primitive_keyframes(action_type: str) -> bool:
    return action_type in PRIMITIVE_KEYFRAME_ACTIONS


def requires_rig(action_type: str) -> bool:
    return action_type in RIGGED_ONLY_ACTIONS