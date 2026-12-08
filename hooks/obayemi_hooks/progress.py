"""Track which skills a session loaded and what it changed since its last review."""

from collections.abc import Sequence
from enum import StrEnum
from pathlib import Path

from obayemi_hooks.transcript import ToolUse

PLUGIN = "obayemi-rules"
EDITING_TOOLS = frozenset({"Edit", "Write", "MultiEdit", "NotebookEdit"})


class Skill(StrEnum):
    VCS_WORKTREE = "vcs-worktree"
    COMMIT = "commit"
    WORKFLOWS = "workflows"
    REVIEW = "review-and-refine"


def is_invocation(use: ToolUse, skill: Skill) -> bool:
    return use.name == "Skill" and use.input.get("skill") in {skill, f"{PLUGIN}:{skill}"}


def invoked(skill: Skill, uses: Sequence[ToolUse]) -> bool:
    return any(is_invocation(use, skill) for use in uses)


def edits_project(use: ToolUse, cwd: Path) -> bool:
    path = use.input.get("file_path") or use.input.get("notebook_path")
    return use.name in EDITING_TOOLS and isinstance(path, str) and Path(path).is_relative_to(cwd)


def unreviewed(uses: Sequence[ToolUse], changing_commands: frozenset[str], cwd: Path) -> bool:
    """Tell whether a file of `cwd` changed after the last review.

    `changing_commands` holds the ids of the shell commands seen changing files.
    """
    reviews = [index for index, use in enumerate(uses) if is_invocation(use, Skill.REVIEW)]
    since_review = uses[reviews[-1] + 1 :] if reviews else uses
    return any(edits_project(use, cwd) or use.id in changing_commands for use in since_review)
