# Testing

Tests come first, TDD style: for every feature and every bugfix, write the
failing test before the code that makes it pass.

- red, green, refactor: see the test fail for the right reason before
  implementing, a test that never failed proves nothing
- a bugfix starts with the test that reproduces the bug
- every feature carries tests: add new ones or update the existing ones

Three levels, kept clearly apart, each in its own directory or target:

- unit: one function or one type in isolation, no io, no network, no
  database, no clock, no filesystem
- integration: a few units working together across a real boundary, the
  database, the filesystem, an http handler, a queue
- system: the whole thing driven from the outside, the way a caller or a
  user drives it

Their proportions:

- as many unit tests as possible, they are the bulk of the suite
- integration tests only where a boundary can actually break, never to
  re-test logic a unit test already covers
- system tests only for the critical paths, they are the slowest and the
  most brittle
- test a behaviour at the lowest level that can prove it and only there,
  so the levels overlap as little as possible
- tests target business logic, never the language, the framework or a
  library
- keep coverage above 80%
