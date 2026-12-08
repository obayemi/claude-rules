"""What a hook event knows about the session it belongs to."""

from dataclasses import dataclass
from functools import cached_property

from obayemi_hooks import progress
from obayemi_hooks.protocol import HookInput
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
        return progress.unreviewed(self.uses, self.state.changing_commands(), self.hook.cwd)
