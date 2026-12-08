import unittest
from pathlib import Path

from obayemi_hooks.protocol import HookEvent, HookInput


class HookInputTest(unittest.TestCase):
    def test_reads_a_bash_tool_event(self) -> None:
        hook = HookInput.parse(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "a1-b2",
                "cwd": "/repo",
                "transcript_path": "/t.jsonl",
                "tool_name": "Bash",
                "tool_use_id": "toolu_01",
                "tool_input": {"command": "ls"},
            }
        )

        self.assertEqual(hook.event, HookEvent.PreToolUse)
        self.assertEqual(hook.session_id, "a1-b2")
        self.assertEqual(hook.cwd, Path("/repo"))
        self.assertEqual(hook.transcript, Path("/t.jsonl"))
        self.assertEqual(
            (hook.tool_name, hook.tool_use_id, hook.command), ("Bash", "toolu_01", "ls")
        )
        self.assertFalse(hook.in_subagent)

    def test_blanks_ids_unfit_for_file_names(self) -> None:
        hook = HookInput.parse({"session_id": "../../etc", "tool_use_id": 3})

        self.assertEqual((hook.session_id, hook.tool_use_id), (None, None))

    def test_reads_known_events_and_drops_unknown_ones(self) -> None:
        self.assertIs(HookInput.parse({"hook_event_name": "Stop"}).event, HookEvent.Stop)
        self.assertIsNone(HookInput.parse({"hook_event_name": "Notification"}).event)
        self.assertIsNone(HookInput.parse({}).event)

    def test_tolerates_missing_fields(self) -> None:
        hook = HookInput.parse({"tool_input": "not a mapping", "stop_hook_active": "yes"})

        self.assertEqual(hook.command, "")
        self.assertIsNone(hook.transcript)
        self.assertFalse(hook.stop_hook_active)

    def test_ignores_non_string_fields(self) -> None:
        hook = HookInput.parse(
            {
                "transcript_path": 3,
                "tool_input": {"command": 1, "name": 2, "scriptPath": 4},
            }
        )

        self.assertEqual((hook.command, hook.workflow_name), ("", ""))
        self.assertEqual((hook.workflow_script, hook.transcript), (None, None))

    def test_flags_events_from_subagents(self) -> None:
        self.assertTrue(HookInput.parse({"agent_id": "agent-1"}).in_subagent)

    def test_reads_the_workflow_a_tool_call_runs(self) -> None:
        by_path = HookInput.parse({"tool_input": {"scriptPath": "/p/workflows/a.js"}})
        by_name = HookInput.parse({"tool_input": {"name": "plugin:a"}})

        self.assertEqual(
            (by_path.workflow_script, by_path.workflow_name), (Path("/p/workflows/a.js"), "")
        )
        self.assertEqual((by_name.workflow_script, by_name.workflow_name), (None, "plugin:a"))


if __name__ == "__main__":
    unittest.main()
