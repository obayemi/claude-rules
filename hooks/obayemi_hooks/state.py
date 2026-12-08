"""What the hooks remember about a session between two events.

Each entry is a file of its own, so hooks running in parallel never race.
"""

import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SessionState:
    root: Path

    def remember_before(self, tool_use_id: str, fingerprint: str) -> None:
        (self.root / "before").mkdir(parents=True, exist_ok=True)
        (self.root / "before" / tool_use_id).write_text(fingerprint)

    def take_before(self, tool_use_id: str) -> str | None:
        path = self.root / "before" / tool_use_id
        try:
            fingerprint = path.read_text()
        except FileNotFoundError:
            return None
        path.unlink()
        return fingerprint

    def mark_changing(self, tool_use_id: str) -> None:
        (self.root / "changing").mkdir(parents=True, exist_ok=True)
        (self.root / "changing" / tool_use_id).touch()

    def changing_commands(self) -> frozenset[str]:
        directory = self.root / "changing"
        return (
            frozenset(path.name for path in directory.iterdir())
            if directory.exists()
            else frozenset()
        )

    def forget(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
