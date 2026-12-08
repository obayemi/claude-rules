import unittest

from obayemi_hooks.commands import CommandKind
from obayemi_hooks.decisions import Allow, Deny, at_stop, before_bash, before_workflow
from obayemi_hooks.progress import Skill
from obayemi_hooks.transcript import ToolUse


def loaded(*skills: Skill) -> list[ToolUse]:
    return [ToolUse("s", "Skill", {"skill": skill.value}) for skill in skills]


class BeforeBashTest(unittest.TestCase):
    def test_plain_commands_pass(self) -> None:
        self.assertEqual(before_bash(CommandKind.OTHER, [], unreviewed=True), Allow())

    def test_vcs_commands_need_the_vcs_skill(self) -> None:
        decision = before_bash(CommandKind.VCS, [], unreviewed=False)

        self.assertIsInstance(decision, Deny)
        self.assertIn("vcs-worktree", str(decision))

    def test_vcs_commands_pass_once_the_skill_is_loaded(self) -> None:
        uses = loaded(Skill.VCS_WORKTREE)

        self.assertEqual(before_bash(CommandKind.VCS, uses, unreviewed=True), Allow())

    def test_commits_need_the_commit_skill(self) -> None:
        decision = before_bash(CommandKind.COMMIT, loaded(Skill.VCS_WORKTREE), unreviewed=False)

        self.assertIn("`commit`", str(decision))

    def test_commits_need_a_review_of_every_change(self) -> None:
        uses = loaded(Skill.VCS_WORKTREE, Skill.COMMIT)

        self.assertIn(
            "review-and-refine", str(before_bash(CommandKind.COMMIT, uses, unreviewed=True))
        )
        self.assertEqual(before_bash(CommandKind.COMMIT, uses, unreviewed=False), Allow())


class BeforeWorkflowTest(unittest.TestCase):
    def test_workflows_need_the_workflows_skill(self) -> None:
        self.assertIn("`workflows`", str(before_workflow([])))
        self.assertEqual(before_workflow(loaded(Skill.WORKFLOWS)), Allow())


class AtStopTest(unittest.TestCase):
    def test_unreviewed_changes_keep_the_turn_going(self) -> None:
        decision = at_stop(unreviewed=True, stop_hook_active=False)

        self.assertIn("review-and-refine", str(decision))

    def test_a_reviewed_turn_ends(self) -> None:
        self.assertEqual(at_stop(unreviewed=False, stop_hook_active=False), Allow())

    def test_a_turn_already_kept_going_ends_to_avoid_a_loop(self) -> None:
        self.assertEqual(at_stop(unreviewed=True, stop_hook_active=True), Allow())


if __name__ == "__main__":
    unittest.main()
