"""Read the tool uses of a Claude Code session out of its transcript."""

import json
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

SLASH_COMMAND = re.compile(r"<command-name>/([^<\s]+)</command-name>")


@dataclass(frozen=True)
class ToolUse:
    id: str
    name: str
    input: Mapping[str, Any] = field(default_factory=dict)


def message_content(line: str) -> list[Any] | str:
    try:
        entry = json.loads(line)
    except json.JSONDecodeError:
        return []
    if not isinstance(entry, dict) or not isinstance(entry.get("message"), dict):
        return []
    content = entry["message"].get("content", [])
    return content if isinstance(content, str | list) else []


def tool_uses(content: list[Any] | str) -> Iterator[ToolUse]:
    if isinstance(content, str):
        for command in SLASH_COMMAND.findall(content):
            yield ToolUse("", "Skill", {"skill": command})
        return
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            yield ToolUse(block.get("id", ""), block.get("name", ""), block.get("input", {}))


def parse_transcript(lines: Iterable[str]) -> list[ToolUse]:
    """List every tool use, slash commands included as skill invocations, in order."""
    return [use for line in lines for use in tool_uses(message_content(line))]
