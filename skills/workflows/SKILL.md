---
name: workflows
description: Use before writing a Workflow script or spawning several parallel agents, to decide whether the split pays off and how to shape, staff and phase it.
---

# Workflows

When to spawn one:

- a workflow pays off when the work splits into slices that share no state
  and do not wait on each other, and costs more than it saves when they do
- the split has to be real: slices that would edit the same files are one
  slice, not two
- spawn as few agents as the split needs, an agent with nothing of its own
  to do is pure overhead

How to shape it:

- start a downstream agent as soon as the upstream it depends on lands,
  never at the end of the whole phase
- give every parallel agent its own worktree, so no two of them write to
  the same working copy
- hand each agent the context it needs, and get its conclusion back rather
  than its raw material
- an agent that fails reports the slice it could not do, it never drops it
  silently

Models and effort:

- plan and review with the strongest model at the highest effort, implement
  with the faster and cheaper ones
- reviewing an output deserves more effort than producing it, the rest of
  the run is built on what the review let through

Phases and tests:

- while the tests of a phase run, write the next phase in its own worktree
- stop the next phase only when the tests reveal an architectural problem
  that invalidates the rest of the implementation, otherwise fix the issues
  and rebase the next phase onto the fix
