import json
import unittest
from typing import Any

from obayemi_hooks.transcript import ToolUse, parse_transcript


def assistant(*blocks: dict[str, Any]) -> str:
    return json.dumps({"type": "assistant", "message": {"content": list(blocks)}})


def user(content: str | list[dict[str, Any]]) -> str:
    return json.dumps({"type": "user", "message": {"content": content}})


class ParseTranscriptTest(unittest.TestCase):
    def test_collects_tool_uses_in_order(self) -> None:
        lines = [
            assistant(
                {"type": "text", "text": "hi"},
                {"type": "tool_use", "id": "a", "name": "Edit", "input": {"file_path": "/x"}},
            ),
            user([{"type": "tool_result", "tool_use_id": "a", "content": "ok"}]),
            assistant({"type": "tool_use", "id": "b", "name": "Bash", "input": {"command": "ls"}}),
        ]

        self.assertEqual(
            parse_transcript(lines),
            [
                ToolUse("a", "Edit", {"file_path": "/x"}),
                ToolUse("b", "Bash", {"command": "ls"}),
            ],
        )

    def test_slash_commands_count_as_skill_invocations(self) -> None:
        lines = [user("<command-name>/obayemi-rules:commit</command-name>\n<command-args>")]

        self.assertEqual(
            parse_transcript(lines), [ToolUse("", "Skill", {"skill": "obayemi-rules:commit"})]
        )

    def test_skips_lines_that_are_not_messages(self) -> None:
        lines = ["", "{not json", json.dumps({"type": "summary"}), json.dumps([1])]

        self.assertEqual(parse_transcript(lines), [])


if __name__ == "__main__":
    unittest.main()
