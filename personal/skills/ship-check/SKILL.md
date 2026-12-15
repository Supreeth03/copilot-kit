---
name: ship-check
description: Final checks before committing, pushing or opening a pull request. Use whenever work is about to be committed or proposed as a PR.
---
# Ship check

Run in order; report each result with the command used. Stop at the first failure and fix or report it.

1. **Scope**: `git status`, `git diff --stat`. Only task-related files; no stray scripts, generated output,
   notebooks with outputs, data dumps, or `.work/` files.
2. **Secrets**: after `git add`, `python $HOME/.copilot/hooks/secret_guard.py --staged` prints `clean`.
3. **Data**: no real transcripts, names, phone numbers, emails, addresses, order or account numbers anywhere in
   the diff (code, tests, fixtures, logs, docs).
4. **Checks**: run the project's tests, linters and type checks (commands in AGENTS.md / README). All pass.
   New behaviour has tests; no existing test was weakened.
5. **Review**: risky or non-trivial changes have had a `reviewer` pass; blockers are fixed or answered.
6. **AI changes**: evaluation before/after results are included (`eval` skill).
7. **PR description**: what and why (link the story), how it was verified (commands + results), assumptions and
   question ledger, what is not verified, risks and rollback. Use the repo's PR template if it has one.
8. **Commit** on a feature branch with a clear message. Do not push unless asked.
