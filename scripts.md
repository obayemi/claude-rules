# Temporary scripts and analysis

Where they live:

- never write test or analysis scripts in the repo
- write them in the session scratchpad directory, never in /tmp
- when a script checks whether a feature works, write a unit or integration
  test instead

Costly work runs in a subagent:

- analysis that sweeps many files, produces large output, or iterates on a
  script until it works, runs in a subagent, never in the parent context
- so does the bulk writing that comes with it: the scratch scripts, the
  intermediate files, the generated fixtures
- the subagent keeps the raw material in its own context and reports back
  the conclusion only, with the paths and the identifiers needed to act on
  it
- the parent never pulls in what it does not need: no full file dumps, no
  whole command logs, no intermediate results
