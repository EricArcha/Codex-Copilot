#!/usr/bin/env python3
"""Use the standalone launcher's Python entry point."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name("codex-copilot")), run_name="__main__")
