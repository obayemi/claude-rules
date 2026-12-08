"""Drive the plugin hooks the way Claude Code runs them."""

import json
import os
import subprocess
from pathlib import Path
from typing import Any

PLUGIN_ROOT = Path(__file__).resolve().parents[2]


def hook_commands(event: str) -> list[str]:
    config = json.loads((PLUGIN_ROOT / "hooks" / "hooks.json").read_text())
    return [hook["command"] for group in config["hooks"][event] for hook in group["hooks"]]


def run_hook(
    event: str, payload: dict[str, Any], env: dict[str, str] | None = None
) -> dict[str, Any]:
    [command] = hook_commands(event)
    result = subprocess.run(
        ["/bin/sh", "-c", command],
        input=json.dumps({"hook_event_name": event, **payload}),
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(PLUGIN_ROOT), **(env or {})},
    )
    return json.loads(result.stdout) if result.stdout else {}
