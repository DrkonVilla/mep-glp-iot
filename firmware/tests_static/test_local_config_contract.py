from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
SOURCE = (ROOT / "src" / "main.cpp").read_text(encoding="utf-8")
IGNORE = (PROJECT / ".gitignore").read_text(encoding="utf-8")


def test_optional_local_config_is_supported_and_secret_file_is_ignored():
    assert '__has_include("mep_config_local.h")' in SOURCE
    assert '#include "mep_config_local.h"' in SOURCE
    assert (ROOT / "include" / "mep_config.example.h").exists()
    assert "firmware/include/mep_config_local.h" in IGNORE
