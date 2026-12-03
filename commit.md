# Commits

- commit after every feature, so every revision is recoverable and every
  error is easy to undo
- the summary is a single line conventional commit describing the impact of
  the change, never its implementation
- add a body only when it explains changes the summary cannot carry
- wrap the summary at 50 columns and the body at 72
- a refactor is its own commit, never folded into the feature it follows
