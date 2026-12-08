import json
from pathlib import Path

from obayemi_hooks.protocol import ToolUseId
from obayemi_hooks.transcript import ToolUse

PLUGIN_ROOT = Path(__file__).resolve().parents[1]


def tool_use_line(use_id: str, name: str, **tool_input: object) -> str:
    """Return the JSON transcript line of an assistant message with one tool_use block."""
    block = {"type": "tool_use", "id": use_id, "name": name, "input": tool_input}
    return json.dumps({"type": "assistant", "message": {"content": [block]}})


def skill_use(name: str) -> ToolUse:
    """Return the tool use that loads the skill `name`."""
    return ToolUse(ToolUseId("s"), "Skill", {"skill": name})
