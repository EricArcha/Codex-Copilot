"""Fixed Copilot pins. A client catalog can rule out a pin, never grant a new one."""
from __future__ import annotations

import json
import subprocess
from types import MappingProxyType

from .process import run_codex

ASTRA = "gpt-6.3-astra"
SOL = "gpt-6.2-sol"
TERRA = "gpt-6.1-terra"
LUNA = "gpt-6-luna"

DATA_MODEL = (SOL, "medium")
ROLE_CONFIGURATION = MappingProxyType({
    "copilot_scout": (LUNA, "high"),
    "copilot_investigator": (SOL, "medium"),
    "copilot_planner": (SOL, "high"),
    "copilot_worker": (SOL, "medium"),
    "copilot_terra_worker": (TERRA, "high"),
    "copilot_reviewer": (SOL, "high"),
    "copilot_final_reviewer": (SOL, "high"),
    "copilot_astra_final_reviewer": (ASTRA, "high"),
})
WRITER_ROLES = frozenset({"copilot_worker", "copilot_terra_worker"})


def catalog() -> set[tuple[str, str]] | None:
    """Read the CLI resolved on PATH. Never persist the raw catalog or stderr."""
    try:
        result = run_codex(["debug", "models"], capture_output=True, text=True,
                           encoding="utf-8", check=True, timeout=5)
        models = json.loads(result.stdout)["models"]
        if not isinstance(models, list):
            return None
        return {(model["slug"], level["effort"]) for model in models
                for level in model["supported_reasoning_levels"]
                if isinstance(model["slug"], str) and isinstance(level["effort"], str)}
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return None
