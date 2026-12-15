# Copilot kit

A compact, evidence-based GitHub Copilot setup for building clean, correct and secure code, from requirements
through build, test and evaluation. Personal by default: it lives in `~/.copilot/` and touches a team repository
only with verified commands and secret-safety lines, after approval.

## Contents
`personal/` → `~/.copilot/` (all repositories):
- `copilot-instructions.md`: working style. Risk-scaled effort, two never-skipped rules (evidence before
  claims; never weaken a check), facts-vs-decisions questioning, secrets and data rules. Paste it into the
  Copilot app's "App instructions" too.
- `skills/`
  - `deliver`: user-invoked router, `/deliver <story>`.
  - `requirements`, `tdd`, `debug`, `security-check`, `eval`, `simplify`, `ship-check`.
- `agents/`
  - `planner`: read-only plan with a test per task.
  - `reviewer`: fresh-context review across separate spec, correctness, security and simplicity axes.
- `instructions/`: path-scoped rules for security, tests, and AI/ML quality.
- `hooks/`: secret guard.
  - Denies agent edits containing credentials or touching secret files.
  - Denies `--no-verify`, force-push, and commits or pushes that contain secrets.
  - **Asks** before tests are skipped, xfailed or deleted.
  - `--install` adds the same checks as git pre-commit and pre-push hooks.

`repo/` (proposal for a team repo, approval required):
- `AGENTS.md`: verified commands plus rules with reasons only.
- `.gitignore` secret lines.
- PR template.

`BOOTSTRAP.md`: everything in one prompt. Paste it into Copilot at the repo root. Regenerate with
`python build_bootstrap.py`, which first checks the kit:
- skill names and descriptions;
- skill size of 60 lines or fewer;
- no Local-only agent fields;
- always-on files of 70 lines or fewer;
- client-appropriate wording;
- no secrets.

`tests/`: 48 zero-token tests (`python -m pytest -q tests`).

## Things to verify on first install [CHECK]
- **Model names:** the agents' `model:` value must match the model picker exactly. Current value:
  `Claude Opus 5.5 (copilot)`. If the agent warns about an unknown model, delete the `model:` line and the
  agent uses whatever model is selected in the picker.
- **Personal hook:** confirm it runs, and that `$HOME` expands in the hook command on your shell. Ask the agent to
  write a fake key into a file; it should be blocked.
- **App instructions:** confirm the app reads `~/.copilot` skills and agents. It reads CLI skills per the docs;
  agents should appear in the picker.

