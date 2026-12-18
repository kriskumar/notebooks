"""The SD Lab -> notebooks export reproduces the published Medicare for All app."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SDLAB = (Path.home() / "sdlab/models/macro_economic_impact_various_parts_economy_medicare"
         / "macro_economic_impact_various_parts_economy_medicare.py")


def _load():
    spec = importlib.util.spec_from_file_location("sdlab_export", ROOT / "scripts/sdlab_export_medicare_for_all.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.skipif(not SDLAB.exists(), reason="SD Lab model not on this machine")
def test_export_reproduces_the_published_app():
    assert _load().export(SDLAB.read_text()) == (ROOT / "apps/medicare_for_all.py").read_text()
