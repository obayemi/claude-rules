"""Guard the actions that need a skill, or a review, first."""

from dataclasses import dataclass
from functools import cached_property

from obayemi_hooks import decisions
from obayemi_hooks.commands import CommandKind, classify
from obayemi_hooks.decisions import Deny
from obayemi_hooks.fingerprint import fingerprint
from obayemi_hooks.progress import unreviewed
from obayemi_hooks.protocol import HookInput, Output, block_stop, deny_tool
from obayemi_hooks.state import SessionState
from obayemi_hooks.transcript import ToolUse, parse_transcript


@dataclass(frozen=True)
class Session:
    hook: HookInput
    state: SessionState

    @cached_property
    def uses(self) -> list[ToolUse]:
        if self.hook.transcript is None or not self.hook.transcript.exists():
            return []
        with self.hook.transcript.open() as lines:
            return parse_transcript(lines)

    def unreviewed(self) -> bool:
        return unreviewed(self.uses, self.state.changing_commands(), self.hook.cwd)


def before_bash(session: Session) -> Output | None:
    kind = classify(session.hook.command)
    decision = decisions.before_bash(kind, session.uses, unreviewed=session.unreviewed())
    if isinstance(decision, Deny):
        return deny_tool(decision.reason)
    if kind == CommandKind.OTHER and (before := fingerprint(session.hook.cwd)):
        session.state.remember_before(session.hook.tool_use_id, before)
    return None


def before_tool(session: Session) -> Output | None:
    match session.hook.tool_name:
        case "Bash":
            return before_bash(session)
        case "Workflow":
            decision = decisions.before_workflow(session.uses)
            return deny_tool(decision.reason) if isinstance(decision, Deny) else None
        case _:
            return None


def after_bash(session: Session) -> None:
    """Mark the command as changing files when the tree moved while it ran."""
    before = session.state.take_before(session.hook.tool_use_id)
    if before is not None and fingerprint(session.hook.cwd) != before:
        session.state.mark_changing(session.hook.tool_use_id)


def at_stop(session: Session) -> Output | None:
    decision = decisions.at_stop(
        unreviewed=session.unreviewed(), stop_hook_active=session.hook.stop_hook_active
    )
    return block_stop(decision.reason) if isinstance(decision, Deny) else None
