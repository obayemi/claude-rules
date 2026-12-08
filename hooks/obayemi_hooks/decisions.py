"""Decide whether a guarded action may go on."""

from collections.abc import Sequence
from dataclasses import dataclass

from obayemi_hooks.commands import CommandKind
from obayemi_hooks.progress import PLUGIN, Skill, invoked
from obayemi_hooks.transcript import ToolUse


@dataclass(frozen=True)
class Deny:
    reason: str


def require(skill: Skill, before: str) -> Deny:
    return Deny(f"Invoke the `{skill}` skill of {PLUGIN} before {before}, then retry.")


REVIEW_FIRST = Deny(
    f"Files changed since the last review: invoke the `{Skill.REVIEW}` skill of "
    f"{PLUGIN} on those changes before committing or ending the turn."
)


def before_bash(kind: CommandKind, uses: Sequence[ToolUse], *, unreviewed: bool) -> Deny | None:
    if kind >= CommandKind.VCS and not invoked(Skill.VCS_WORKTREE, uses):
        return require(Skill.VCS_WORKTREE, "any version control command")
    if kind == CommandKind.COMMIT and not invoked(Skill.COMMIT, uses):
        return require(Skill.COMMIT, "committing")
    if kind == CommandKind.COMMIT and unreviewed:
        return REVIEW_FIRST
    return None


def before_workflow(uses: Sequence[ToolUse], *, shipped: bool) -> Deny | None:
    """Let the workflows shipped by the plugin run, they are designed already."""
    if shipped or invoked(Skill.WORKFLOWS, uses):
        return None
    return require(Skill.WORKFLOWS, "a workflow")


def at_stop(*, unreviewed: bool, stop_hook_active: bool) -> Deny | None:
    """Keep the turn going once to review its changes, never twice in a row."""
    return REVIEW_FIRST if unreviewed and not stop_hook_active else None
