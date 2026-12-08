---
name: vcs-worktree
description: Use before any version control action (status, diff, log, describe, commit, rebase, bookmark, branch, push) and before starting any development, to pick jujutsu or git and to isolate the work in its own worktree.
---

# Version control

- before any vcs action (show changes or history, read repo status, list
  ignored or conflicted files), find out which vcs backs the repo
- assume jujutsu first, fall back to git only when the repo is not a jj repo
- in a jj repo, describe the change before working on it with
  `jj describe -m '<msg>'`, then close it with `jj commit -m '<msg>'` or
  `jj new`
- split a change with `jj split` whenever it holds more than one atomic unit

## Worktree workflow

- use jj worktrees, and git worktrees strictly for non jj repos
- start every development in a new worktree under `.worktree/<feature>`,
  with its own new change and bookmark, based on the latest bookmark of the
  default worktree, so no collision with another change or branch is possible
- ask before implementation whether the work lands on the origin bookmark
  automatically or stays on its own branch
- once the implementation validates, rebase onto the origin bookmark and
  validate again
- delete the worktree once the default worktree is confirmed to know its
  commits
