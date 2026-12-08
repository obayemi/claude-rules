---
name: review-and-refine
description: Use after every change to files, however small, before running the quality tools, before committing and before ending the turn, to review and refine the produced code with the review-pass workflow.
---

# Review and refinement

Every single development is followed by a review and refinement pass before
it counts as done, however small the change was. The pass belongs to the
development, it is not an optional follow up, and it runs before the
quality tools and before the commit of the feature.

Run it with the `review-pass` workflow this plugin ships, never inline in
the session that wrote the code and never as a hand-written workflow:

- call the Workflow tool with `scriptPath` set to
  `${CLAUDE_PLUGIN_ROOT}/workflows/review-pass.js`
- pass `args` as an object holding:
  - `repo`: absolute path of the working copy holding the change
  - `vcs`: `jj` or `git`
  - `range`: the revset or git range selecting the change to review
  - `target`: the change or branch the refinements land on, a new change
    on top of the feature, so refinements stay separate from it
  - `checks`: the shell command running the formatter, the linters, the
    type checker and the tests of the repository
  - `summary`: optionally, one sentence on what the change does

What the workflow guarantees:

- one read-only analysis agent per refinement goal, all started together
- a single planning step fixes the full list of refinement tasks before
  any of them starts, merging the tasks that share a file, and logs its
  size: the task count never grows after it
- every task is spawned at once, each in its own worktree, so the whole
  list shows in `/workflows` from the start, queued past the concurrency
  limit
- each task builds its unit test net before refactoring, re-runs the tests
  it touched and the checks, and reports what it skipped and why
- one integration step lands every finished task as its own change on the
  target and runs the checks

After the run:

- report from the result of the workflow, never drop one silently:
  - the rejected findings, each with its reason
  - the skipped refinements of each landed task, each with its reason
  - the unfinished tasks by id and files: the run does not return why they
    failed, their agent failed or their checks did not pass
  - the goals whose analysis failed (`blindGoals`)
  - the integration report, including anything that failed to land and any
    failing check
- findings that surfaced during the refinements are not acted on: list
  them, a further pass is a new run of the workflow the user asks for

Enforcement:

- installing this plugin is the explicit opt-in to run this workflow, it
  needs no `workflows` skill since its design is fixed
- run the formatter before invoking this skill, so the quality tools that
  follow change no file
- any file change made after this skill is invoked counts as unreviewed:
  the plugin hooks refuse the next commit until the skill is invoked again,
  and keep the turn going once to run it
