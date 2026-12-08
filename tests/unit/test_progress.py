import unittest
from pathlib import Path

from obayemi_hooks.progress import Skill, invoked, unreviewed
from obayemi_hooks.protocol import ToolUseId
from obayemi_hooks.transcript import ToolUse
from tests.support import skill_use

CWD = Path("/repo")


def edit(path: str, tool: str = "Edit") -> ToolUse:
    return ToolUse(ToolUseId("e"), tool, {"file_path": path})


class InvokedTest(unittest.TestCase):
    def test_accepts_the_bare_and_the_namespaced_name(self) -> None:
        self.assertTrue(invoked(Skill.COMMIT, [skill_use("commit")]))
        self.assertTrue(invoked(Skill.COMMIT, [skill_use("obayemi-rules:commit")]))

    def test_ignores_other_skills_and_tools(self) -> None:
        uses = [
            skill_use("other:commit"),
            skill_use("workflows"),
            ToolUse(ToolUseId("b"), "Bash", {"command": "x"}),
        ]

        self.assertFalse(invoked(Skill.COMMIT, uses))


class UnreviewedTest(unittest.TestCase):
    def test_nothing_changed_needs_no_review(self) -> None:
        self.assertFalse(
            unreviewed([ToolUse(ToolUseId("b"), "Bash", {"command": "ls"})], frozenset(), CWD)
        )

    def test_an_edit_in_the_project_needs_a_review(self) -> None:
        for tool in ["Edit", "Write", "MultiEdit", "NotebookEdit"]:
            with self.subTest(tool=tool):
                self.assertTrue(unreviewed([edit("/repo/src/a.py", tool)], frozenset(), CWD))

    def test_a_notebook_path_counts_as_a_file(self) -> None:
        use = ToolUse(ToolUseId("n"), "NotebookEdit", {"notebook_path": "/repo/a.ipynb"})

        self.assertTrue(unreviewed([use], frozenset(), CWD))

    def test_edits_outside_the_project_need_no_review(self) -> None:
        self.assertFalse(unreviewed([edit("/home/me/.claude/memory/x.md")], frozenset(), CWD))
        self.assertFalse(unreviewed([edit("/repository/a.py")], frozenset(), CWD))

    def test_a_review_covers_the_edits_before_it(self) -> None:
        uses = [edit("/repo/a.py"), skill_use("obayemi-rules:review-and-refine")]

        self.assertFalse(unreviewed(uses, frozenset(), CWD))

    def test_an_edit_after_the_review_needs_another(self) -> None:
        uses = [skill_use("review-and-refine"), edit("/repo/a.py")]

        self.assertTrue(unreviewed(uses, frozenset(), CWD))

    def test_a_shell_command_that_changed_files_needs_a_review(self) -> None:
        uses = [
            skill_use("review-and-refine"),
            ToolUse(ToolUseId("sed"), "Bash", {"command": "sed -i x a"}),
        ]

        self.assertTrue(unreviewed(uses, frozenset({ToolUseId("sed")}), CWD))
        self.assertFalse(unreviewed(uses, frozenset({ToolUseId("other")}), CWD))


if __name__ == "__main__":
    unittest.main()
