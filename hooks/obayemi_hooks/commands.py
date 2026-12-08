"""Recognise the version control commands hidden in a shell command line."""

import re
import shlex
from collections.abc import Iterator
from enum import IntEnum
from pathlib import PurePath


class CommandKind(IntEnum):
    """What a command line does, ordered from the least to the most guarded."""

    OTHER = 0
    VCS = 1
    COMMIT = 2


SEPARATORS = "();<>|&\n"
ASSIGNMENT = re.compile(r"[A-Za-z_]\w*=")
OPTIONS_WITH_VALUE = frozenset(
    {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "-R", "--repository", "--config"}
)
COMMITS = {"git": frozenset({"commit"}), "jj": frozenset({"commit", "ci", "new", "split"})}


def tokens(command: str) -> list[str]:
    lexer = shlex.shlex(command, posix=True, punctuation_chars=SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:
        return command.split()


def segments(command: str) -> Iterator[list[str]]:
    segment: list[str] = []
    for token in tokens(command):
        if set(token) <= set(SEPARATORS):
            yield segment
            segment = []
        else:
            segment.append(token)
    yield segment


def subcommand(arguments: list[str]) -> str | None:
    skip_value = False
    for argument in arguments:
        if skip_value:
            skip_value = False
        elif argument in OPTIONS_WITH_VALUE:
            skip_value = True
        elif not argument.startswith("-"):
            return argument
    return None


def classify_segment(words: list[str]) -> CommandKind:
    while words and ASSIGNMENT.match(words[0]):
        words = words[1:]
    if not words:
        return CommandKind.OTHER
    program = PurePath(words[0]).name
    if program not in COMMITS:
        return CommandKind.OTHER
    if subcommand(words[1:]) in COMMITS[program]:
        return CommandKind.COMMIT
    return CommandKind.VCS


def classify(command: str) -> CommandKind:
    """Classify a shell command line by its most guarded segment."""
    return max(map(classify_segment, segments(command)))
