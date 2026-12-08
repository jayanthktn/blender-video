import os
from pathlib import Path

import pytest

from storyscene.blender.executable import discover_blender_exe
from storyscene.blender.runner import probe_blender_background
from storyscene.config import Settings


@pytest.mark.blender
def test_blender_probe_if_configured():
    if not os.environ.get("STORYSCENE_BLENDER_EXE"):
        pytest.skip("STORYSCENE_BLENDER_EXE not set")
    settings = Settings.load()
    exe = discover_blender_exe(settings)
    assert exe.is_file()
    out = probe_blender_background(settings)
    assert "Blender" in out