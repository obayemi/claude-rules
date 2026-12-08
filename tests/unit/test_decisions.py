import unittest

from obayemi_hooks.commands import CommandKind
from obayemi_hooks.decisions import Deny, at_stop, before_bash, before_workflow
from obayemi_hooks.progress import Skill
from obayemi_hooks.transcript import ToolUse
from tests.support import skill_use


def loaded(*skills: Skill) -> list[ToolUse]:
    return [skill_use(skill.value) for skill in skills]


class BeforeBashTest(unittest.TestCase):
    def test_plain_commands_pass(self) -> None:
        self.assertIsNone(before_bash(CommandKind.OTHER, [], unreviewed=True))

    def test_vcs_commands_need_the_vcs_skill(self) -> None:
        decision = before_bash(CommandKind.VCS, [], unreviewed=False)

        self.assertIsInstance(decision, Deny)
        assert decision is not None
        self.assertIn("vcs-worktree", decision.reason)

    def test_vcs_commands_pass_once_the_skill_is_loaded(self) -> None:
        uses = loaded(Skill.VCS_WORKTREE)

        self.assertIsNone(before_bash(CommandKind.VCS, uses, unreviewed=True))

    def test_commits_need_the_commit_skill(self) -> None:
        decision = before_bash(CommandKind.COMMIT, loaded(Skill.VCS_WORKTREE), unreviewed=False)

        assert decision is not None
        self.assertIn("`commit`", decision.reason)

    def test_commits_need_a_review_of_every_change(self) -> None:
        uses = loaded(Skill.VCS_WORKTREE, Skill.COMMIT)

        denied = before_bash(CommandKind.COMMIT, uses, unreviewed=True)
        assert denied is not None
        self.assertIn("review-and-refine", denied.reason)
        self.assertIsNone(before_bash(CommandKind.COMMIT, uses, unreviewed=False))


class BeforeWorkflowTest(unittest.TestCase):
    def test_workflows_need_the_workflows_skill(self) -> None:
        denied = before_workflow([], shipped=False)
        assert denied is not None
        self.assertIn("`workflows`", denied.reason)
        self.assertIsNone(before_workflow(loaded(Skill.WORKFLOWS), shipped=False))

    def test_workflows_shipped_by_the_plugin_need_no_skill(self) -> None:
        self.assertIsNone(before_workflow([], shipped=True))


class AtStopTest(unittest.TestCase):
    def test_unreviewed_changes_keep_the_turn_going(self) -> None:
        decision = at_stop(unreviewed=True, stop_hook_active=False)

        assert decision is not None
        self.assertIn("review-and-refine", decision.reason)

    def test_a_reviewed_turn_ends(self) -> None:
        self.assertIsNone(at_stop(unreviewed=False, stop_hook_active=False))

    def test_a_turn_already_kept_going_ends_to_avoid_a_loop(self) -> None:
        self.assertIsNone(at_stop(unreviewed=True, stop_hook_active=True))


if __name__ == "__main__":
    unittest.main()
