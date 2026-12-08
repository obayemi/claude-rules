"""The JSON Claude Code hands to hooks, and the JSON they answer with."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, NewType

Output = dict[str, Any]
SessionId = NewType("SessionId", str)
ToolUseId = NewType("ToolUseId", str)

SAFE_ID = re.compile(r"[\w-]+")


class HookEvent(StrEnum):
    SessionStart = "SessionStart"
    UserPromptSubmit = "UserPromptSubmit"
    PreToolUse = "PreToolUse"
    PostToolUse = "PostToolUse"
    Stop = "Stop"
    SessionEnd = "SessionEnd"


def safe_id(value: object) -> str | None:
    """Keep ids usable as file names, `None` for anything else."""
    return value if isinstance(value, str) and SAFE_ID.fullmatch(value) else None


def parse_event(value: object) -> HookEvent | None:
    return next((event for event in HookEvent if event == value), None)


@dataclass(frozen=True)
class HookInput:
    event: HookEvent | None
    session_id: SessionId | None
    cwd: Path
    transcript: Path | None
    tool_name: str
    tool_use_id: ToolUseId | None
    command: str
    in_subagent: bool
    stop_hook_active: bool
    workflow_script: Path | None
    workflow_name: str

    @classmethod
    def parse(cls, payload: Mapping[str, Any]) -> "HookInput":
        tool_input = payload.get("tool_input")
        tool_input = tool_input if isinstance(tool_input, dict) else {}
        command = tool_input.get("command")
        script = tool_input.get("scriptPath")
        name = tool_input.get("name")
        transcript = payload.get("transcript_path")
        session_id = safe_id(payload.get("session_id"))
        tool_use_id = safe_id(payload.get("tool_use_id"))
        return cls(
            event=parse_event(payload.get("hook_event_name")),
            session_id=None if session_id is None else SessionId(session_id),
            cwd=Path(payload.get("cwd") or "."),
            transcript=Path(transcript) if isinstance(transcript, str) else None,
            tool_name=str(payload.get("tool_name", "")),
            tool_use_id=None if tool_use_id is None else ToolUseId(tool_use_id),
            command=command if isinstance(command, str) else "",
            in_subagent=bool(payload.get("agent_id")),
            stop_hook_active=payload.get("stop_hook_active") is True,
            workflow_script=Path(script) if isinstance(script, str) else None,
            workflow_name=name if isinstance(name, str) else "",
        )


def additional_context(event: HookEvent, text: str) -> Output:
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def deny_tool(reason: str) -> Output:
    return {
        "hookSpecificOutput": {
            "hookEventName": HookEvent.PreToolUse,
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def block_stop(reason: str) -> Output:
    return {"decision": "block", "reason": reason}
