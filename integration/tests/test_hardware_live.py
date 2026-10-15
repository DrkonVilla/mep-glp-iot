import os
import shutil

import pytest


pytestmark = pytest.mark.hardware


def _hardware_enabled() -> bool:
    return os.getenv("MEP_HARDWARE") == "1"


def test_live_runtime_prerequisites_are_explicitly_available():
    if not _hardware_enabled():
        pytest.skip("Set MEP_HARDWARE=1 on the Windows pilot host to run live integration checks")

    missing = [name for name in ("docker", "pio") if shutil.which(name) is None]
    assert not missing, f"Missing required live tools: {', '.join(missing)}"
