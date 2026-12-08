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


def text(value: object) -> str:
    return value if isinstance(value, str) else ""


def optional_path(value: object) -> Path | None:
    return Path(value) if isinstance(value, str) else None


def mapping(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, dict) else {}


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
        tool_input = mapping(payload.get("tool_input"))
        session_id = safe_id(payload.get("session_id"))
        tool_use_id = safe_id(payload.get("tool_use_id"))
        return cls(
            event=parse_event(payload.get("hook_event_name")),
            session_id=None if session_id is None else SessionId(session_id),
            cwd=Path(payload.get("cwd") or "."),
            transcript=optional_path(payload.get("transcript_path")),
            tool_name=str(payload.get("tool_name", "")),
            tool_use_id=None if tool_use_id is None else ToolUseId(tool_use_id),
            command=text(tool_input.get("command")),
            in_subagent=bool(payload.get("agent_id")),
            stop_hook_active=payload.get("stop_hook_active") is True,
            workflow_script=optional_path(tool_input.get("scriptPath")),
            workflow_name=text(tool_input.get("name")),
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
