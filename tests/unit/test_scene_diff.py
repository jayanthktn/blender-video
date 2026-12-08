from storyscene.refinement.refinement_parser import RefinementRequest
from storyscene.refinement.scene_diff import apply_refinements
from storyscene.schemas.scene import SceneManifest


def test_lighting_refinement():
    base = SceneManifest(
        scene_id="scene_001",
        project_id="minimal_scene",
        title="T",
        duration_seconds=10,
    )
    ref = RefinementRequest(instructions=["Make the forest lighting slightly darker."])
    result = apply_refinements(base, ref)
    assert result.manifest.lighting.preset == "dark"
    assert result.incremental_safe