---
name: review-and-refine
description: Use after every change to files, however small, before running the quality tools, before committing and before ending the turn, to review and refine the produced code with a workflow.
---

# Review and refinement

Every single development is followed by a review and refinement pass before
it counts as done, however small the change was.

The pass reads the produced code together with the code it touches or
relates to, then refactors towards these goals:

- reduce reading complexity, so the next reader follows the code without
  backtracking
- reduce line count for the same behaviour, never by sacrificing clarity
- remove every duplication that has no extremely valid structural reason
- make each block, branch and function simpler and shorter
- make full use of the type system, so invalid states are unrepresentable
  and intent is carried by types rather than by convention or comments
- improve modularity, splitting code into modules until the main code reads
  as a summary of what happens
- replace custom code by a library whenever one does the job, or extract a
  standalone domain into its own library under `vendor/` in the repo
- leave no dead code behind, and no feature rendered useless by a new one:
  what the change superseded is deleted by the change itself
- bring the docs and the examples of everything the change touched back up
  to date, so nothing documents a behaviour that no longer exists

The pass belongs to the development, it is not an optional follow up, and
it runs before the quality tools and before the commit of the feature.

Run the whole pass as a workflow, never inline in the session that wrote
the code:

- analysis phase: one agent per goal above, each reading the produced code
  and the code around it and reporting the refinements it finds, with the
  file, the goal it serves and why it is worth doing
- analysis agents only read, so the analysis stays independent from the
  context that produced the code
- an empty report is a valid result, never invent refinements to fill it
- refinement phase: one agent per independent refinement, starting as soon
  as the analysis that found it lands, phased so that refinements touching
  the same module run in sequence
- no refactor without a unit test net: before touching anything, the agent
  checks that every unit it is about to rewrite is covered by unit tests,
  and writes the missing ones first, against the current behaviour
- those tests are seen passing before the refactor starts, so they pin the
  behaviour the refactor has to preserve, and they stay after it
- every refinement agent re-runs the tests covering what it touched: a
  refactor that changes behaviour is a bug
- commit refinements as their own change, separate from the feature
- when a refinement is deliberately skipped, say which one and why

Enforcement:

- installing this plugin is the explicit opt-in to run this pass as a
  workflow, load the `workflows` skill before writing it
- run the formatter before invoking this skill, and have every refinement
  agent leave its code formatted, so the quality tools that follow change
  no file
- any file change made after this skill is invoked counts as unreviewed:
  the plugin hooks refuse the next commit until the skill is invoked again,
  and keep the turn going once to run it
