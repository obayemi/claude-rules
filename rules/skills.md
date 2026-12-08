# Skills

Invoke the skills of the `obayemi-rules` plugin at these moments,
before acting, even when their content seems already known:

- `vcs-worktree`: before the first version control command of a task, and
  before starting any development
- `commit`: before creating a commit or closing a change
- `workflows`: before writing a workflow of your own or spawning several
  parallel agents; the workflows this plugin ships, such as `review-pass`,
  need none
- `review-and-refine`: after every change to files, before the quality
  tools, before any commit and before ending the turn
