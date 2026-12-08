"""Entry point dispatching every Claude Code hook event of the plugin."""

import json
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from obayemi_hooks import gates
from obayemi_hooks.context import build_context, load_rules
from obayemi_hooks.protocol import HookInput, Output, additional_context
from obayemi_hooks.state import SessionState

REMINDER = (
    "obayemi-rules: invoke `review-and-refine` after changing files and before "
    "committing or ending the turn, `commit` before committing, `vcs-worktree` "
    "before version control, `workflows` before spawning a workflow."
)


def handle(payload: Mapping[str, Any], plugin_root: Path, state_root: Path) -> Output | None:
    """Answer the hook event described by `payload`, `None` when it needs no answer."""
    hook = HookInput.parse(payload)
    if hook.in_subagent:
        return None
    session = gates.Session(hook, SessionState(state_root / hook.session_id))
    match hook.event:
        case "SessionStart":
            rules = build_context(load_rules(plugin_root / "rules"))
            return additional_context(hook.event, rules)
        case "UserPromptSubmit":
            return additional_context(hook.event, REMINDER)
        case "PreToolUse":
            return gates.before_tool(session)
        case "PostToolUse" if hook.tool_name == "Bash":
            gates.after_bash(session)
        case "Stop":
            return gates.at_stop(session)
        case "SessionEnd":
            session.state.forget()
    return None


def state_root() -> Path:
    if data := os.environ.get("CLAUDE_PLUGIN_DATA"):
        return Path(data) / "sessions"
    state_home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(state_home) / "obayemi-rules" / "sessions"


def main() -> None:
    output = handle(json.load(sys.stdin), Path(os.environ["CLAUDE_PLUGIN_ROOT"]), state_root())
    if output is not None:
        json.dump(output, sys.stdout)
