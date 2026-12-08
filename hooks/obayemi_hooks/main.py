"""Entry point dispatching every Claude Code hook event of the plugin."""

import json
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from obayemi_hooks.context import build_context, load_rules

Output = dict[str, Any]


def additional_context(event: str, text: str) -> Output:
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def handle(payload: Mapping[str, Any], plugin_root: Path) -> Output | None:
    """Answer the hook event described by `payload`, `None` when it needs no answer."""
    match payload.get("hook_event_name"):
        case "SessionStart":
            return additional_context(
                "SessionStart", build_context(load_rules(plugin_root / "rules"))
            )
        case _:
            return None


def main() -> None:
    output = handle(json.load(sys.stdin), Path(os.environ["CLAUDE_PLUGIN_ROOT"]))
    if output is not None:
        json.dump(output, sys.stdout)
