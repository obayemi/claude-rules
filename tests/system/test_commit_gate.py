import tempfile
import unittest
from pathlib import Path

from tests.integration.gitrepo import init_repo
from tests.support import tool_use_line
from tests.system.plugin import run_hook


class CommitGateTest(unittest.TestCase):
    def test_an_unreviewed_commit_is_refused_until_reviewed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = init_repo(Path(tmp) / "repo")
            transcript = Path(tmp) / "session.jsonl"
            transcript.write_text(
                "".join(
                    f"{line}\n"
                    for line in (
                        tool_use_line("s1", "Skill", skill="obayemi-rules:vcs-worktree"),
                        tool_use_line("s2", "Skill", skill="obayemi-rules:commit"),
                        tool_use_line("e1", "Edit", file_path=str(repo / "tracked.txt")),
                    )
                )
            )
            commit = {
                "session_id": "s",
                "transcript_path": str(transcript),
                "cwd": str(repo),
                "tool_name": "Bash",
                "tool_use_id": "b1",
                "tool_input": {"command": "jj commit -m 'feat: x'"},
            }
            env = {"CLAUDE_PLUGIN_DATA": str(Path(tmp) / "data")}

            refused = run_hook("PreToolUse", commit, env)
            with transcript.open("a") as lines:
                lines.write(
                    tool_use_line("s3", "Skill", skill="obayemi-rules:review-and-refine") + "\n"
                )
            accepted = run_hook("PreToolUse", commit, env)

        self.assertEqual(refused["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(accepted, {})


if __name__ == "__main__":
    unittest.main()
