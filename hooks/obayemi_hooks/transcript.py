"""Read the tool uses of a Claude Code session out of its transcript."""

import json
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass

from obayemi_hooks.protocol import ToolUseId

SLASH_COMMAND = re.compile(r"<command-name>/([^<\s]+)</command-name>")


@dataclass(frozen=True)
class ToolUse:
    id: ToolUseId | None
    name: str
    input: Mapping[str, object]


def message_content(line: str) -> list[Mapping[str, object]] | str:
    try:
        entry = json.loads(line)
    except json.JSONDecodeError:
        return []
    if not isinstance(entry, dict) or not isinstance(entry.get("message"), dict):
        return []
    content = entry["message"].get("content", [])
    if isinstance(content, str):
        return content
    return (
        [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []
    )


def slash_command_invocations(text: str) -> Iterator[ToolUse]:
    for command in SLASH_COMMAND.findall(text):
        yield ToolUse(None, "Skill", {"skill": command})


def tool_use_blocks(blocks: list[Mapping[str, object]]) -> Iterator[ToolUse]:
    for block in blocks:
        name, use_id, tool_input = block.get("name"), block.get("id"), block.get("input")
        if block.get("type") == "tool_use" and isinstance(name, str):
            yield ToolUse(
                ToolUseId(use_id) if isinstance(use_id, str) else None,
                name,
                tool_input if isinstance(tool_input, dict) else {},
            )


def tool_uses(content: list[Mapping[str, object]] | str) -> Iterator[ToolUse]:
    if isinstance(content, str):
        yield from slash_command_invocations(content)
    else:
        yield from tool_use_blocks(content)


def parse_transcript(lines: Iterable[str]) -> list[ToolUse]:
    """List every tool use, slash commands included as skill invocations, in order."""
    return [use for line in lines for use in tool_uses(message_content(line))]
