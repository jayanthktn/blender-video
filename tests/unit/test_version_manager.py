from pathlib import Path

from storyscene.refinement.version_manager import VersionManager


def test_version_allocation(tmp_path: Path):
    root = tmp_path / "out" / "proj" / "scene"
    vm = VersionManager(root)
    assert vm.allocate_next_version() == "v001"
    vm.version_dir("v001").mkdir(parents=True)
    assert vm.allocate_next_version() == "v002"
    vm.mark_success("v001")
    ptr = vm.load_latest()
    assert ptr.latest_successful_version == "v001"