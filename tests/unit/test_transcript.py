import json
import unittest
from pathlib import Path
from typing import Any

from obayemi_hooks.progress import unreviewed
from obayemi_hooks.protocol import ToolUseId
from obayemi_hooks.transcript import ToolUse, parse_transcript


def assistant(*blocks: object) -> str:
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
                ToolUse(ToolUseId("a"), "Edit", {"file_path": "/x"}),
                ToolUse(ToolUseId("b"), "Bash", {"command": "ls"}),
            ],
        )

    def test_slash_commands_count_as_skill_invocations(self) -> None:
        lines = [user("<command-name>/obayemi-rules:commit</command-name>\n<command-args>")]

        self.assertEqual(
            parse_transcript(lines), [ToolUse(None, "Skill", {"skill": "obayemi-rules:commit"})]
        )

    def test_tolerates_tool_uses_with_malformed_fields(self) -> None:
        lines = [
            assistant(
                {"type": "tool_use", "id": "a", "name": "Edit", "input": None},
                {"type": "tool_use", "id": "b"},
                "not a block",
                {"type": "tool_use", "id": 3, "name": "Edit", "input": {"file_path": "/repo/x"}},
            )
        ]

        uses = parse_transcript(lines)

        self.assertEqual(uses[0], ToolUse(ToolUseId("a"), "Edit", {}))
        self.assertEqual(len(uses), 2)
        self.assertTrue(unreviewed(uses, frozenset(), Path("/repo")))

    def test_skips_lines_that_are_not_messages(self) -> None:
        lines = ["", "{not json", json.dumps({"type": "summary"}), json.dumps([1])]

        self.assertEqual(parse_transcript(lines), [])


if __name__ == "__main__":
    unittest.main()
