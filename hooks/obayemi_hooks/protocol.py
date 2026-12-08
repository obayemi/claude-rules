"""The JSON Claude Code hands to hooks, and the JSON they answer with."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

Output = dict[str, Any]

SAFE_ID = re.compile(r"[\w-]+")


def safe_id(value: object) -> str:
    """Keep ids usable as file names, blanking anything else."""
    return value if isinstance(value, str) and SAFE_ID.fullmatch(value) else ""


@dataclass(frozen=True)
class HookInput:
    event: str
    session_id: str
    cwd: Path
    transcript: Path | None
    tool_name: str
    tool_use_id: str
    command: str
    in_subagent: bool
    stop_hook_active: bool

    @classmethod
    def parse(cls, payload: Mapping[str, Any]) -> "HookInput":
        tool_input = payload.get("tool_input")
        command = tool_input.get("command") if isinstance(tool_input, dict) else None
        transcript = payload.get("transcript_path")
        return cls(
            event=str(payload.get("hook_event_name", "")),
            session_id=safe_id(payload.get("session_id")),
            cwd=Path(payload.get("cwd") or "."),
            transcript=Path(transcript) if isinstance(transcript, str) else None,
            tool_name=str(payload.get("tool_name", "")),
            tool_use_id=safe_id(payload.get("tool_use_id")),
            command=command if isinstance(command, str) else "",
            in_subagent=bool(payload.get("agent_id")),
            stop_hook_active=payload.get("stop_hook_active") is True,
        )


def additional_context(event: str, text: str) -> Output:
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def deny_tool(reason: str) -> Output:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def block_stop(reason: str) -> Output:
    return {"decision": "block", "reason": reason}
