"""Installed plugin entrypoint; project data remains in the selected workspace."""

import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "runtime"))
from fundpilot.research import main

if __name__ == "__main__":
    raise SystemExit(main(plugin_root=PLUGIN))
