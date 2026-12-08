"""Identify the content of a working tree, whatever is committed or staged."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import NewType

Fingerprint = NewType("Fingerprint", str)


def git(cwd: Path, *arguments: str, env: dict[str, str] | None = None) -> str | None:
    executable = shutil.which("git")
    if executable is None:
        return None
    result = subprocess.run(
        [executable, *arguments], cwd=cwd, env=env, capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else None


def fingerprint(cwd: Path) -> Fingerprint | None:
    """Hash every file git would track in the tree holding `cwd`, `None` outside git.

    The hash is a git tree written from a scratch copy of the index, so the real
    index stays untouched and its stat cache keeps the hashing fast.
    """
    index = git(cwd, "rev-parse", "--path-format=absolute", "--git-path", "index")
    if index is None:
        return None
    with tempfile.TemporaryDirectory() as scratch:
        scratch_index = Path(scratch) / "index"
        if Path(index).exists():
            shutil.copyfile(index, scratch_index)
        env = {**os.environ, "GIT_INDEX_FILE": str(scratch_index)}
        if git(cwd, "add", "--all", env=env) is None:
            return None
        tree = git(cwd, "write-tree", env=env)
        return None if tree is None else Fingerprint(tree)
