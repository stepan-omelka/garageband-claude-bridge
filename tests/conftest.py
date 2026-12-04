import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def demo_spec() -> dict:
    return json.loads((ROOT / "examples" / "demo_song.json").read_text())


@pytest.fixture(autouse=True)
def _output_dir(tmp_path, monkeypatch):
    """Never write into the real ~/Music during tests."""
    out = tmp_path / "out"
    monkeypatch.setenv("GB_BRIDGE_OUTPUT_DIR", str(out))
    return out
