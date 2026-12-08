"""What the hooks remember about a session between two events.

Each entry is a file of its own, so hooks running in parallel never race.
"""

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from obayemi_hooks.fingerprint import Fingerprint
from obayemi_hooks.protocol import ToolUseId


def state_root() -> Path:
    if data := os.environ.get("CLAUDE_PLUGIN_DATA"):
        return Path(data) / "sessions"
    state_home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(state_home) / "obayemi-rules" / "sessions"


@dataclass(frozen=True)
class SessionState:
    root: Path

    def remember_before(self, tool_use_id: ToolUseId, fingerprint: Fingerprint) -> None:
        (self.root / "before").mkdir(parents=True, exist_ok=True)
        (self.root / "before" / tool_use_id).write_text(fingerprint)

    def take_before(self, tool_use_id: ToolUseId) -> Fingerprint | None:
        path = self.root / "before" / tool_use_id
        try:
            fingerprint = path.read_text()
        except FileNotFoundError:
            return None
        path.unlink()
        return Fingerprint(fingerprint)

    def mark_changing(self, tool_use_id: ToolUseId) -> None:
        (self.root / "changing").mkdir(parents=True, exist_ok=True)
        (self.root / "changing" / tool_use_id).touch()

    def changing_commands(self) -> frozenset[ToolUseId]:
        return frozenset(ToolUseId(path.name) for path in (self.root / "changing").glob("*"))

    def forget(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
