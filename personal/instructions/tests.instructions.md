---
applyTo: "**/test*/**,**/*test*.*"
description: How tests are written in this repository
---
# Tests
- Test behaviour through public interfaces, not implementation details. One behaviour per test, named after it.
- Every bug fix starts with a failing test that reproduces it.
- Cover the edge cases that matter: empty input, malformed input, boundaries, failure of external calls.
- No network, cloud or real model calls in unit tests: use fakes or recorded fixtures. Integration tests that need
  them are marked and skipped by default.
- Fixtures use synthetic data only. Never copy real transcripts or customer details into the repo.
- Never weaken or delete a test to make it pass. If a test looks wrong, say why and ask.
