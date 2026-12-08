"""Guard the actions that need a skill, or a review, first."""

from obayemi_hooks import decisions
from obayemi_hooks.commands import CommandKind, classify
from obayemi_hooks.fingerprint import fingerprint
from obayemi_hooks.protocol import Output, block_stop, deny_tool
from obayemi_hooks.session import Session


def before_bash(session: Session) -> Output | None:
    kind = classify(session.hook.command)
    if decision := decisions.before_bash(kind, session.uses, unreviewed=session.unreviewed()):
        return deny_tool(decision.reason)
    tool_use_id = session.hook.tool_use_id
    if (
        kind == CommandKind.OTHER
        and tool_use_id is not None
        and (before := fingerprint(session.hook.cwd))
    ):
        session.state.remember_before(tool_use_id, before)
    return None


def before_workflow(session: Session) -> Output | None:
    if decision := decisions.before_workflow(session.uses, shipped=session.runs_shipped_workflow()):
        return deny_tool(decision.reason)
    return None


def before_tool(session: Session) -> Output | None:
    match session.hook.tool_name:
        case "Bash":
            return before_bash(session)
        case "Workflow":
            return before_workflow(session)
        case _:
            return None


def after_bash(session: Session) -> None:
    """Mark the command as changing files when the tree moved while it ran."""
    tool_use_id = session.hook.tool_use_id
    if tool_use_id is None:
        return
    before = session.state.take_before(tool_use_id)
    if before is not None and fingerprint(session.hook.cwd) != before:
        session.state.mark_changing(tool_use_id)


def after_tool(session: Session) -> None:
    match session.hook.tool_name:
        case "Bash":
            after_bash(session)


def at_stop(session: Session) -> Output | None:
    decision = decisions.at_stop(
        unreviewed=session.unreviewed(), stop_hook_active=session.hook.stop_hook_active
    )
    if decision:
        return block_stop(decision.reason)
    return None
