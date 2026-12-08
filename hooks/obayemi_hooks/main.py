"""Entry point dispatching every Claude Code hook event of the plugin."""

import json
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from obayemi_hooks import gates
from obayemi_hooks.context import REMINDER, session_rules
from obayemi_hooks.protocol import HookEvent, HookInput, Output, additional_context
from obayemi_hooks.session import Session
from obayemi_hooks.state import SessionState, state_root


def handle(payload: Mapping[str, Any], plugin_root: Path, state_root: Path) -> Output | None:
    """Answer the hook event described by `payload`, `None` when it needs no answer."""
    hook = HookInput.parse(payload)
    if hook.in_subagent or hook.event is None:
        return None
    match hook.event:
        case HookEvent.SessionStart:
            return additional_context(hook.event, session_rules(plugin_root))
        case HookEvent.UserPromptSubmit:
            return additional_context(hook.event, REMINDER)
        case _:
            return handle_session(hook, plugin_root, state_root)


def handle_session(hook: HookInput, plugin_root: Path, state_root: Path) -> Output | None:
    """Answer the events that need the state of the session they belong to."""
    if hook.session_id is None:
        return None
    session = Session(hook, SessionState(state_root / hook.session_id), plugin_root / "workflows")
    match hook.event:
        case HookEvent.PreToolUse:
            return gates.before_tool(session)
        case HookEvent.PostToolUse:
            gates.after_tool(session)
            return None
        case HookEvent.Stop:
            return gates.at_stop(session)
        case HookEvent.SessionEnd:
            session.state.forget()
            return None
        case _:
            return None


def main() -> None:
    output = handle(json.load(sys.stdin), Path(os.environ["CLAUDE_PLUGIN_ROOT"]), state_root())
    if output is not None:
        json.dump(output, sys.stdout)
