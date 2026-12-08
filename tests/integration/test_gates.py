import tempfile
import unittest
from pathlib import Path
from typing import Any

from obayemi_hooks.main import handle
from tests.integration.gitrepo import init_repo
from tests.support import PLUGIN_ROOT, tool_use_line


class GatesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.repo = init_repo(root / "repo")
        self.transcript = root / "session.jsonl"
        self.transcript.write_text("")
        self.state_root = root / "state"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def record(self, *lines: str) -> None:
        with self.transcript.open("a") as transcript:
            transcript.writelines(f"{line}\n" for line in lines)

    def hook(self, event: str, **payload: object) -> dict[str, Any] | None:
        base = {
            "hook_event_name": event,
            "session_id": "session",
            "transcript_path": str(self.transcript),
            "cwd": str(self.repo),
        }
        return handle(base | payload, PLUGIN_ROOT, self.state_root)

    def bash(self, event: str, use_id: str, command: str) -> dict[str, Any] | None:
        return self.hook(
            event, tool_name="Bash", tool_use_id=use_id, tool_input={"command": command}
        )

    def load(self, *skills: str) -> None:
        self.record(*(tool_use_line(f"skill-{skill}", "Skill", skill=skill) for skill in skills))

    def denial(self, output: dict[str, Any] | None) -> str:
        assert output is not None
        specific = output["hookSpecificOutput"]
        self.assertEqual(specific["permissionDecision"], "deny")
        return str(specific["permissionDecisionReason"])

    def test_reminds_the_skills_on_every_prompt(self) -> None:
        output = self.hook("UserPromptSubmit", prompt="hello")

        assert output is not None
        self.assertIn("review-and-refine", output["hookSpecificOutput"]["additionalContext"])

    def test_vcs_commands_wait_for_the_vcs_skill(self) -> None:
        self.assertIn("vcs-worktree", self.denial(self.bash("PreToolUse", "b1", "jj st")))

    def test_commits_wait_for_a_review_of_edited_files(self) -> None:
        self.load("vcs-worktree", "commit")
        self.record(tool_use_line("e1", "Edit", file_path=str(self.repo / "tracked.txt")))

        reason = self.denial(self.bash("PreToolUse", "b1", "git commit -am x"))

        self.assertIn("review-and-refine", reason)

    def test_reviewed_commits_pass(self) -> None:
        self.load("vcs-worktree", "commit")
        self.record(tool_use_line("e1", "Edit", file_path=str(self.repo / "tracked.txt")))
        self.load("obayemi-rules:review-and-refine")

        self.assertIsNone(self.bash("PreToolUse", "b1", "git commit -am x"))

    def test_workflows_wait_for_the_workflows_skill(self) -> None:
        output = self.hook("PreToolUse", tool_name="Workflow", tool_use_id="w1", tool_input={})

        self.assertIn("`workflows`", self.denial(output))

    def test_the_shipped_review_workflow_runs_without_the_workflows_skill(self) -> None:
        for tool_input in [
            {"scriptPath": str(PLUGIN_ROOT / "workflows" / "review-pass.js")},
            {"name": "obayemi-rules:review-pass"},
        ]:
            with self.subTest(tool_input=tool_input):
                output = self.hook(
                    "PreToolUse", tool_name="Workflow", tool_use_id="w1", tool_input=tool_input
                )

                self.assertIsNone(output)

    def test_other_scripts_still_wait_for_the_workflows_skill(self) -> None:
        tool_input = {"scriptPath": str(self.repo / "workflows" / "review-pass.js")}
        output = self.hook(
            "PreToolUse", tool_name="Workflow", tool_use_id="w1", tool_input=tool_input
        )

        self.assertIn("`workflows`", self.denial(output))

    def test_a_turn_without_changes_ends(self) -> None:
        self.assertIsNone(self.hook("Stop", stop_hook_active=False))

    def test_a_turn_with_edits_reviews_them_before_ending(self) -> None:
        self.record(tool_use_line("e1", "Write", file_path=str(self.repo / "new.txt")))

        output = self.hook("Stop", stop_hook_active=False)

        assert output is not None
        self.assertEqual(output["decision"], "block")
        self.assertIn("review-and-refine", output["reason"])

    def test_shell_commands_changing_files_need_a_review(self) -> None:
        command = "sed -i s/one/two/ tracked.txt"
        self.record(tool_use_line("b1", "Bash", command=command))
        self.assertIsNone(self.bash("PreToolUse", "b1", command))
        (self.repo / "tracked.txt").write_text("two\n")
        self.assertIsNone(self.bash("PostToolUse", "b1", command))

        self.assertIsNotNone(self.hook("Stop", stop_hook_active=False))

    def test_shell_commands_leaving_files_alone_need_no_review(self) -> None:
        self.record(tool_use_line("b1", "Bash", command="ls"))
        self.bash("PreToolUse", "b1", "ls")
        self.bash("PostToolUse", "b1", "ls")

        self.assertIsNone(self.hook("Stop", stop_hook_active=False))

    def test_a_finished_session_forgets_its_state(self) -> None:
        self.bash("PreToolUse", "b1", "ls")
        self.assertTrue((self.state_root / "session").exists())

        self.hook("SessionEnd")

        self.assertFalse((self.state_root / "session").exists())

    def test_an_unsafe_session_id_never_touches_the_state_root(self) -> None:
        self.bash("PreToolUse", "b1", "ls")

        handle(
            {"hook_event_name": "SessionEnd", "session_id": "../x", "cwd": str(self.repo)},
            PLUGIN_ROOT,
            self.state_root,
        )

        self.assertTrue((self.state_root / "session").exists())

    def test_a_shell_command_without_a_tool_use_id_is_left_alone(self) -> None:
        output = self.hook("PreToolUse", tool_name="Bash", tool_input={"command": "ls"})

        self.assertIsNone(output)

    def test_subagents_are_left_to_their_parent(self) -> None:
        output = self.hook(
            "PreToolUse",
            agent_id="agent",
            tool_name="Bash",
            tool_use_id="b1",
            tool_input={"command": "git commit"},
        )

        self.assertIsNone(output)


if __name__ == "__main__":
    unittest.main()
