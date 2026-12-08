"""Decide whether a guarded action may go on."""

from collections.abc import Sequence
from dataclasses import dataclass

from obayemi_hooks.commands import CommandKind
from obayemi_hooks.progress import Skill, invoked
from obayemi_hooks.transcript import ToolUse


@dataclass(frozen=True)
class Allow:
    pass


@dataclass(frozen=True)
class Deny:
    reason: str

    def __str__(self) -> str:
        return self.reason


Decision = Allow | Deny


def require(skill: Skill, before: str) -> Deny:
    return Deny(f"Invoke the `{skill}` skill of obayemi-rules before {before}, then retry.")


REVIEW_FIRST = Deny(
    "Files changed since the last review: invoke the `review-and-refine` skill of "
    "obayemi-rules on those changes before committing or ending the turn."
)


def before_bash(kind: CommandKind, uses: Sequence[ToolUse], *, unreviewed: bool) -> Decision:
    if kind >= CommandKind.VCS and not invoked(Skill.VCS_WORKTREE, uses):
        return require(Skill.VCS_WORKTREE, "any version control command")
    if kind == CommandKind.COMMIT and not invoked(Skill.COMMIT, uses):
        return require(Skill.COMMIT, "committing")
    if kind == CommandKind.COMMIT and unreviewed:
        return REVIEW_FIRST
    return Allow()


def before_workflow(uses: Sequence[ToolUse]) -> Decision:
    return Allow() if invoked(Skill.WORKFLOWS, uses) else require(Skill.WORKFLOWS, "a workflow")


def at_stop(*, unreviewed: bool, stop_hook_active: bool) -> Decision:
    """Keep the turn going once to review its changes, never twice in a row."""
    return REVIEW_FIRST if unreviewed and not stop_hook_active else Allow()
