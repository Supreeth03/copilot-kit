---
name: tdd
description: Build a feature or behaviour change test-first in small vertical slices. Use when implementing new behaviour or changing existing behaviour in code that has, or should have, tests.
---
# Test-driven build

## Loop (one behaviour at a time)
1. Pick the next acceptance check from the brief (or the request).
2. Write one test for it at a public boundary (function, class API, HTTP endpoint, CLI), not internals.
3. Run it and **watch it fail for the expected reason**. A test you never saw fail proves nothing.
4. Write the simplest code that makes it pass.
5. Run the **whole relevant suite**, not just the new test. Fix regressions before moving on.
6. Tidy up only with tests green. Repeat with the next check.

## What makes a test worth keeping
- It reads like the requirement: name says the behaviour, assertion checks the observable outcome.
- Expected values come from an independent source (spec, worked example, literal), never recomputed the way the
  code computes them.
- It would fail if the behaviour broke. Ask: "what bug would this catch?" If none, drop it.
- Covers the edges that matter: empty, malformed, boundary, duplicate, external call failing, permissions.
  Behaviour the brief does not specify (e.g. rejecting invalid input) is an assumption: list it and ask,
  rather than silently adding it.
- Mocks only at real boundaries (network, cloud, model APIs, clock). Never mock the thing under test.
- Synthetic data only.

## Strength check for critical logic
For core business rules, parsers, metric calculations and security checks, check the tests actually bite:
temporarily break the code (flip a condition, change a boundary, return early) and confirm a test fails; or run
a mutation tool if the project has one (e.g. `mutmut`). Coverage alone is not evidence.

## Rules
- Never edit, skip or delete an existing test to make your change pass. If an old test encodes behaviour the
  request changes, say which test, quote the requirement that changes it, and update it openly.
- Where test-first is impractical (exploratory spike, generated code, pure config), say so and add tests after.
