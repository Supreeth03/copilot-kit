---
name: debug
description: Find and fix the root cause of a bug, failing test, crash, wrong output or performance problem. Use before proposing any fix for something that is broken.
---
# Debug by evidence

1. **Build a red signal first.** One command that reproduces the failure quickly and deterministically: a
   failing test, a script, a fixture run, a replayed input. Pin time, seeds and network. Until this exists, do
   not theorise from reading code. If you cannot build it, stop and say what you need (access, a redacted
   sample, permission to add temporary logging).
2. **Read the evidence fully**: the whole error and stack trace, recent changes (`git log`, `git diff`),
   config and environment differences. Compare with similar code that works.
3. **Minimise**: strip the reproduction until every remaining piece is needed.
4. **Hypothesise**: list 2–5 ranked, falsifiable causes: "If X is the cause, then changing Y makes it pass."
5. **Test one hypothesis at a time** with the smallest probe (debugger, targeted log tagged `[DEBUG-<id>]`).
   One variable per probe. Don't stack fixes.
6. **Fix the root cause**, not the symptom, with the red signal turned into a regression test that fails before
   the fix and passes after. Run the full relevant suite.
7. **Clean up**: remove debug logs (search for the tag) and throwaway scripts. State the root cause and the
   evidence in the PR description.

## Stop rules
- Three failed fix attempts: stop, summarise what was ruled out, and question the design with me before a fourth.
- "I don't understand X yet" is an acceptable status. Guessing is not.
- Redact secrets and personal data from anything you paste or log.
