from storyscene.schemas.scene import ActionSpec, SceneManifest


def test_action_bounds():
    m = SceneManifest(
        scene_id="s",
        project_id="p",
        title="T",
        duration_seconds=10,
        characters=[],
    )
    assert m.fps == 24


def test_invalid_action_type():
    try:
        ActionSpec(action_id="a", type="fly", start_seconds=0, end_seconds=1)
        assert False, "expected error"
    except ValueError:
        pass