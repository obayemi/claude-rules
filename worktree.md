# Worktree workflow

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
