# Copilot Kit

**An evidence-based, tested setup for GitHub Copilot that makes it plan before it codes, prove before it claims, and refuse to leak secrets or weaken checks.**

Personal by default: it installs into `~/.copilot/` and touches a team repository only with verified commands and secret-safety lines, after approval. Everything ships as one self-installing prompt (`BOOTSTRAP.md`) that Copilot executes itself, which makes it usable on locked-down machines with no package manager.

## What it gives you

- **Working style** with two never-skipped rules: evidence before claims, and never weaken a check.
- **Eight skills**: `deliver` (a risk-scaled router), `requirements`, `tdd`, `debug`, `security-check`, `eval`, `simplify`, `ship-check`.
- **Two agents**: a read-only planner (a test per task) and a fresh-context reviewer (separate spec, correctness, security and simplicity passes).
- **A secret-guard hook** that blocks agent edits containing credentials, secret files, `--no-verify`, force-push and secret-bearing commits, and asks before tests are skipped, xfailed or deleted. It can also install as git pre-commit and pre-push hooks.
- **A thin repo layer**: `AGENTS.md` with verified commands only, secret lines for `.gitignore`, a PR template.

## Architecture

```mermaid
flowchart LR
    subgraph Source["Kit source"]
        P[personal/: instructions, skills, agents, hook]
        R[repo/: AGENTS.md, PR template, gitignore lines]
    end
    B[build_bootstrap.py - lints and generates]
    BS[BOOTSTRAP.md - one self-installing prompt]
    P --> B
    R --> B
    B -->|checks| L{Skill size, always-on size, wording, no secrets}
    L --> BS
    BS -->|pasted into Copilot at repo root| C[Copilot agent]
    C -->|writes| HOME[~/.copilot - personal layer]
    C -->|proposes after approval| REPO[Team repo - thin layer]
    HOME --> G[Secret guard hook]
    G -->|deny or ask| TOOLS[Edits, shell, git]
```

## Components

| Concern | File | Notes |
|---|---|---|
| Context handling | `personal/copilot-instructions.md`, `personal/instructions/` | Always-on file kept to 70 lines or fewer; path-scoped rules for security, tests, AI quality |
| Skills | `personal/skills/*/SKILL.md` | Each 60 lines or fewer, invoked on demand |
| Agents | `personal/agents/` | Planner and reviewer with separated concerns |
| Security | `personal/hooks/secret_guard.py` | Pattern and path detection, git-hook installer, web-access denial |
| Evals | `tests/` | 57 zero-token tests, including a secret-guard test matrix |
| Build checks | `build_bootstrap.py` | Validates names, sizes, wording and absence of secrets before generating |

## Stack

Markdown, YAML front matter (Copilot skills and agents), Python 3 standard library only for the hook and builder, pytest.

## Results

- 57 tests pass in about 30 seconds with no model calls.
- In small proxy experiments (a stand-in agent, small samples): with the kit the agent asked three good clarifying questions where a bare agent silently guessed; a brief let a reviewer find 8 of 8 seeded defects against 5 of 8; a specific rule fixed a personal-data-in-logs flaw (safe in 4 of 4 runs against 0 of 6). Treat these as directional, not statistically strong.

## Setup

1. Copy `personal/` to `~/.copilot/` (or paste `BOOTSTRAP.md` into Copilot at a repository root and let it install itself).
2. Confirm the model name in the agent files matches your model picker, or delete the `model:` line.
3. Ask the agent to write a fake key into a file; the hook should block it.
4. Optional: `python personal/hooks/secret_guard.py --install` adds the git hooks.

```bash
python build_bootstrap.py      # lint the kit and regenerate BOOTSTRAP.md
python -m pytest -q tests      # run the tests
```

See [`KIT-REFERENCE.md`](KIT-REFERENCE.md) for the detailed contents and first-install checklist.

## License

MIT. See `LICENSE`.
