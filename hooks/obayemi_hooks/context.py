"""Always-on rules injected into every session."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from obayemi_hooks.progress import PLUGIN, Skill

CONTEXT_LIMIT = 10_000
"""Characters Claude Code accepts in a hook's additional context."""

REMINDER = (
    f"{PLUGIN}: invoke `{Skill.REVIEW}` after changing files and before "
    f"committing or ending the turn, `{Skill.COMMIT}` before committing, "
    f"`{Skill.VCS_WORKTREE}` before version control, `{Skill.WORKFLOWS}` "
    "before spawning a workflow."
)


@dataclass(frozen=True)
class Rule:
    name: str
    text: str


class ContextTooLargeError(ValueError):
    def __init__(self, size: int) -> None:
        super().__init__(f"rules take {size} characters, over the {CONTEXT_LIMIT} limit")


def load_rules(directory: Path) -> list[Rule]:
    return [Rule(path.stem, path.read_text()) for path in directory.glob("*.md")]


def build_context(rules: Iterable[Rule]) -> str:
    """Wrap the rules, ordered by name, in a tag naming the plugin."""
    body = "\n".join(rule.text for rule in sorted(rules, key=lambda rule: rule.name))
    context = f"<obayemi-rules>\n{body}\n</obayemi-rules>\n"
    if len(context) > CONTEXT_LIMIT:
        raise ContextTooLargeError(len(context))
    return context


def session_rules(plugin_root: Path) -> str:
    return build_context(load_rules(plugin_root / "rules"))
