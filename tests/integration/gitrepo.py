"""Throwaway git repositories for integration tests."""

import shutil
import subprocess
from pathlib import Path

GIT = shutil.which("git") or "git"


def git(repo: Path, *arguments: str) -> None:
    subprocess.run([GIT, "-C", str(repo), *arguments], check=True, capture_output=True)


def init_repo(repo: Path) -> Path:
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "test")
    (repo / "tracked.txt").write_text("one\n")
    git(repo, "add", "tracked.txt")
    git(repo, "commit", "-q", "-m", "init")
    return repo
