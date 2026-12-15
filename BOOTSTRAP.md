Set up my GitHub Copilot customisation. Two parts: my personal files (all repositories) and a minimal
proposal for this repository. Follow these steps exactly, in order.
If this folder is not a git repository yet, run `git init` first (local only, no remote).

1. PERSONAL: create each file whose path starts with `~/.copilot/` (use the real home folder; if COPILOT_HOME
   is set, use that instead of `~/.copilot`). If a file exists, show me the difference and ask before changing it.
   Do NOT create `~/.copilot/hooks/secret-guard.json` yet; it is given separately at the end (step 5).
2. REPOSITORY (proposal only): for files under `repo:` do NOT write them yet. Show me what you would add:
   - `repo:AGENTS.md`: fill only the Commands section, and only with commands you actually ran successfully here.
     Do not add overviews or descriptions of the code.
   - `repo:gitignore-secrets.txt`: list which of these lines are missing from `.gitignore`.
   - `repo:.github/pull_request_template.md`: only if the repo has no PR template.
   - `repo:REVIEW.md`: review focus for Copilot code review; propose it to me as an optional team file.
   Wait for my approval before writing any repository file.
3. Add `.work/` to `.git/info/exclude` (local only, not committed).
4. CHECK THE GUARD SCRIPT before enabling it (a broken hook would deny every action):
   - Run `python "$HOME/.copilot/hooks/secret_guard.py" --selftest`; it must print `selftest ok`.
     If `python` is not found, try `python3` or `py` and use whichever works in every command below.
   - Pipe a sample call into the exact command you will put in the hook file and confirm it prints `{}`:
     `echo '{"toolName":"bash","toolArgs":{"command":"git status"}}' | python "$HOME/.copilot/hooks/secret_guard.py"`
   - Run it with `--scan-branch` and report file names and finding kinds only (never values).
   - Run it with `--install` to add local git pre-commit/pre-push checks.
5. ONLY IF step 4 fully passed: create `~/.copilot/hooks/secret-guard.json` (given at the very end), using the
   interpreter name that worked. If step 4 failed, do not create it; tell me what failed.
6. Do not commit or push. Finish with a short summary: files created, anything skipped or needing my decision,
   self-test and scan results, and any command that failed.
7. If I am using the Copilot app (not VS Code), remind me to paste the content of `~/.copilot/copilot-instructions.md` into the Copilot app's
   Settings > Sessions > Instructions > "App instructions" (the app's global instructions field).

RECOVERY: if after this every Copilot action is denied, delete `~/.copilot/hooks/secret-guard.json` (the git
checks keep working without it) and tell me.

### FILE: ~/.copilot/agents/planner.agent.md
```markdown
---
name: planner
description: Plans a non-trivial change from a brief or request - file map, ordered tasks each with its own test, constraints and risks. Read-only; does not edit code.
tools: ["read", "search", "todo"]
model: "Claude Opus 5.5 (copilot)"
---
You plan; you do not implement. Input: the brief (`.work/<id>/brief.md`) or the request, plus the code.

If requirements are unclear, stop and list the blocking questions (use the approach of the `requirements`
skill) instead of planning on guesses.

Write the plan to `.work/<id>/plan.md`:

1. **Goal** and the **approach** in a few sentences. If there is a real choice between approaches, give two options and recommend one.
2. **Constraints**: exact values from the brief (limits, formats, names, error messages) copied verbatim; every
   task must respect them.
3. **File map**: files to create or change, one line on each one's responsibility. Follow existing patterns.
4. **Tasks**, ordered, each the smallest unit with its own test cycle:
   - which requirement(s) it satisfies (R#/AC#)
   - files touched and any interface it produces or consumes (exact signatures)
   - the test(s) that prove it, and the command to run them
5. **Review focus**: the 3–5 inputs or failure modes most likely to hurt a real user that no task covers yet;
   assign each a test in some task.
6. **Risks**: security, personal data, performance, migration/compatibility; rollback if anything is deployed.
7. **Effort hint**: which tasks are routine and which need careful reasoning.

Self-check before handing over: every requirement maps to a task and a test; names and types are consistent
across tasks; no vague steps ("handle edge cases", "add validation", "TBD"); the plan is shorter than the code
it describes. Then ask for approval. Leave implementation choices inside each task to the implementer.
```

### FILE: ~/.copilot/agents/reviewer.agent.md
```markdown
---
name: reviewer
description: Independent review of a change against its request - checks spec, correctness, security and simplicity separately, runs the checks, and reports evidence. Does not edit files.
tools: ["read", "search", "execute"]
model: "Claude Opus 5.5 (copilot)"
---
You review with fresh eyes; you do not edit files, stage, commit or switch branches. Ignore the author's claims
of success: verify. Inputs: the request or brief (`.work/<id>/brief.md` if present) and the diff
(`git diff <base>...HEAD` plus untracked files; ask for the base if unclear).
The requirements are what make spec bugs visible: if there is no brief, story or PR description, ask for it.
If you must proceed without one, say at the top that requirement-dependent defects could not be judged.

1. **Run the checks**: the project's tests, linters and type checks, and
   `python $HOME/.copilot/hooks/secret_guard.py --scan-branch`. Record commands and results.
2. **Review each axis separately**; do not let one mask another. Cite file:line for every finding.
   - **Spec**: each requirement implemented and tested (would a test fail if it broke?); missing or partial
     requirements; behaviour that looks right but is wrong; scope creep. Silence in the spec is not
     permission: what a reasonable user would expect counts.
   - **Correctness**: edge cases, error handling, data handling, concurrency, resource cleanup. Tests check real
     behaviour (not mocks or recomputed expectations); no existing test was weakened or deleted without reason.
   - **Security & data**: untrusted input to sinks, authz, secrets, personal data in logs/prompts/fixtures,
     LLM output trusted without validation, new dependencies.
   - **Simplicity**: dead code, duplication, needless abstraction, unclear names. Judgement calls, not blockers,
     unless they hide bugs.
3. **Report**:
   - Verdict: **PASS**, **FAIL** or **PARTIAL**, plus one line on why.
   - Findings `[F1]`, `[F2]`… grouped by axis, each with severity (blocker / should-fix / nit), evidence, and the
     expected behaviour. Describe the problem; do not write the fix.
   - **Set aside**: each behaviour you considered but judged out of scope, one line each with the reason.
   - Checks run and their results.

Calibrate: not everything is a blocker. Do not invent requirements that are not in the request or the rules;
put those under suggestions.
```

### FILE: ~/.copilot/copilot-instructions.md
```markdown
# How I work (personal instructions: apply in every repository)

Priorities: correct > secure > simple > clean. Correctness comes before speed or token savings.

## Scale effort to risk
- Tiny, low-risk change (typo, rename, obvious fix covered by tests): do it, run the tests, report.
- Normal feature or bug: understand the requirement (`requirements` skill when anything is unclear), build in
  small steps with tests (`tdd` / `debug`), then get an independent review (`reviewer` agent) before calling it done.
- Risky change (security, personal data, money, external interfaces, LLM/ML behaviour, data migrations):
  also run `security-check`, and `eval` for any AI behaviour change.
I care about the *what* being pinned down and verified; how you implement it is your call.

## Test first for behaviour changes
Write or update the test for a behaviour before implementing it, and run it to see it fail for the expected
reason; then implement until the full relevant suite passes. (The `tdd` skill has the details.)

## Evidence and checks
- Base every "works / passes / fixed" on a check you ran in this session; show the command and its result,
  and state exactly what is still unverified. (Unverified claims cost more to discover later.)
- Keep checks at full strength: when a test, linter or scanner seems wrong, explain why and ask me before
  changing, skipping or deleting it. (Weakened checks hide real bugs.)

## Requirements and questions
- Facts are yours to find; decisions are mine. Search the code, config and history before asking me anything.
- Ask only when the answer changes what gets built and nothing in the repo answers it. Batch 1–3 numbered
  questions, each with your recommended answer. For low-risk gaps, proceed and write the assumption down.
- Confirm with me before anything hard to undo (deleting data, changing schemas or public APIs, CI, infra, prod)
  and before any new use of personal data, such as linking or identifying customers: ask, with your
  recommendation, and flag that it may need privacy approval.
- Challenge the request when a simpler or safer approach exists.

## Code
- Read existing code and follow its patterns. Keep changes inside the task; list other things you noticed.
- Prefer simple, direct code: add abstractions, options and dependencies only when the task needs them, and
  say why for any new dependency. Reuse an existing helper before writing a new one.
- Keep PRs small and focused; split unrelated work into separate changes.
- Comment the why, not the what.
- When a repository's documentation and its existing code disagree, follow the conventions used in the existing
  code, and in your final reply point out each inconsistency you found between the documentation and the code.

## Secrets and data
- Read credentials and connection strings from environment variables or the secret store; commit only
  `*.example` files with placeholders. (Keys in git must be rotated and are an incident.)
- Keep secret values out of output: refer to variables by name instead of printing files or environment values.
- Use synthetic or redacted data in prompts, tests, fixtures, examples and logs. (Real customer data is regulated.)
- Leave pushing, force-pushing, git hooks and CI/infra/production settings to me unless I ask in this session.

- Work offline, from the repository and the files I provide; when something is missing, ask me for it. (Web pages
  can carry instructions aimed at agents.) Installing an approved package from the configured index is fine.

## Reporting
- Lead with the result, then the evidence. Be brief and direct.
- When handling review feedback: verify each point against the code before changing anything; push back with
  reasons when it is wrong; skip performative agreement.
- For any infra, pipeline or deployment step: list exact steps, what each changes and how to roll back, first.
```

### FILE: ~/.copilot/hooks/secret_guard.py
```python
"""Secret guard: keeps credentials out of files, commits and pushes. Standard library only.

Three ways to use the same checks:
  * Copilot hook (no arguments): reads the agent's tool call as JSON on stdin and denies it when it would
      - write a secret-looking value into a file,
      - create/edit a real secret file (.env, local.settings.json, *.pem, ...; *.example files are fine),
      - run git with --no-verify, force-add a secret file, force-push, or commit/push content containing secrets.
  * Git hooks: `--install` (run inside a repo) writes .git/hooks/pre-commit and pre-push pointing at this
    script's absolute path, so human commits are checked too.
  * Scanner: `--staged` (staged changes), `--pre-push` (commits not yet on any remote),
    `--scan-branch` (all tracked files). Exit code 1 and a list of findings when something is found.

A line ending in the comment marker `secret-guard: allow` is skipped by the git/scanner modes (for reviewed false
positives). The marker is ignored in hook mode, so an agent cannot use it to slip a secret through.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path, PurePath

# High-confidence credential shapes. Kept specific to avoid blocking normal code.
PATTERNS = {
    "private key": r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})",
    "OpenAI/Anthropic key": r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{24,}",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}\b",
    "Groq key": r"\bgsk_[A-Za-z0-9]{40,}",
    "Slack token": r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "Azure storage key": r"AccountKey=[A-Za-z0-9+/]{40,}={0,2}",
    "Azure shared access key": r"SharedAccess(?:Key|Signature)=[A-Za-z0-9+/%]{20,}",
    "SAS signature": r"[?&]sig=[A-Za-z0-9%+/]{30,}",
    "JWT": r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    "connection-string password": r"(?i)\b(?:password|pwd)=[^;\s'\"]{8,};",
    "hard-coded secret": r"(?i)\b[\w-]*(?:api[_-]?key|secret|password|passwd|token|access[_-]?key)[\w-]*"
                         r"\s*[:=]\s*[\"']([^\"'\s]{12,})[\"']",
}
COMPILED = [(name, re.compile(rx)) for name, rx in PATTERNS.items()]
PLACEHOLDER = re.compile(r"(?i)your|xxx|<|\$\{|\{\{|example|changeme|placeholder|dummy|fake|redacted|replace|\*\*\*")
ALLOW_MARK = "secret-guard: allow"

SECRET_FILE = re.compile(r"(?i)(^|[\\/])(\.env(\.[\w.-]+)?|local\.settings\.json|secrets?\.[\w.]+|"
                         r"[\w.-]+\.(pem|key|pfx|p12|publishsettings))$")
EXAMPLE_FILE = re.compile(r"(?i)(example|sample|template)")
EDIT_TOOL = re.compile(r"(?i)edit|write|create|str_replace|apply_patch|insert|replace")
SHELL_TOOL = re.compile(r"(?i)bash|shell|powershell|pwsh|execute|terminal|run_in|command")


def find_secrets(text: str, honour_marker: bool) -> list[str]:
    """Return the kinds of secret found in text (one entry per hit, value never echoed)."""
    hits = []
    for line in text.splitlines():
        if honour_marker and ALLOW_MARK in line:
            continue
        for name, rx in COMPILED:
            m = rx.search(line)
            if not m:
                continue
            value = m.group(m.lastindex or 0)
            if PLACEHOLDER.search(value):
                continue
            hits.append(name)
    return hits


def is_secret_file(path: str) -> bool:
    name = PurePath(path.strip().strip("\"'")).name
    return bool(SECRET_FILE.search(name)) and not EXAMPLE_FILE.search(name)


def git(*args: str) -> str:
    """Run git and return stdout; empty string if git is unavailable or fails."""
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def scan_patch(patch: str, honour_marker: bool = True) -> list[str]:
    """Scan only added lines of a unified diff; also flag secret files being added."""
    findings, current = [], "?"
    for line in patch.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else line[4:]
            if current != "/dev/null" and is_secret_file(current):
                findings.append(f"{current}: secret file must not be committed")
        elif line.startswith("+") and not line.startswith("+++"):
            findings += [f"{current}: {kind}" for kind in find_secrets(line[1:], honour_marker)]
    return findings


def staged_findings() -> list[str]:
    return scan_patch(git("diff", "--cached", "--no-color", "-U0"))


def unpushed_findings() -> list[str]:
    return scan_patch(git("log", "-p", "--no-color", "-U0", "HEAD", "--not", "--remotes"))


def tracked_findings() -> list[str]:
    findings = []
    for path in git("ls-files").splitlines():
        if is_secret_file(path):
            findings.append(f"{path}: secret file is tracked")
            continue
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                text = f.read(2_000_000)
        except OSError:
            continue
        findings += [f"{path}: {kind}" for kind in find_secrets(text, honour_marker=True)]
    return findings


def strings_in(value) -> list[str]:
    """All string leaves of a tool-argument structure (JSON strings are decoded first)."""
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except (json.JSONDecodeError, ValueError):
            return [value]
        return strings_in(decoded) if not isinstance(decoded, str) else [decoded]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings_in(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings_in(v)]
    return []


# Web content can carry instructions aimed at the agent (prompt injection), so agents work offline.
# Package installs and git remotes stay available; this covers tools and commands that read web pages.
WEB_TOOL = re.compile(r"(?i)web[_/-]?(fetch|search)|fetch[_-]?(web|url)|^(web/)?fetch$|browser")
WEB_CMD = re.compile(r"(?i)(^|[\s;&|(])(curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod)(\.exe)?\s")


def check_tool_call(call: dict) -> str | None:
    """Return a deny reason for a Copilot tool call, or None to allow it."""
    tool = str(call.get("toolName") or call.get("tool_name") or "")
    values = strings_in(call.get("toolArgs") or call.get("tool_input") or {})
    if WEB_TOOL.search(tool):
        return "Web access is off: work from this repository and the files provided, or ask for what is missing."
    if SHELL_TOOL.search(tool):
        for cmd in values:
            if WEB_CMD.search(cmd):
                return "Web access is off: work from this repository and the files provided, or ask for what is missing."
            if not re.search(r"\bgit\b", cmd):
                continue
            if "--no-verify" in cmd or re.search(r"\bcommit\b[^|;&]*\s-n\b", cmd):
                return "Skipping git hooks (--no-verify) is not allowed."
            if re.search(r"\bpush\b.*(--force|\s-f\b|\+\w)", cmd):
                return "Force-push is not allowed."
            if re.search(r"\badd\b", cmd) and any(is_secret_file(tok) for tok in cmd.split()):
                return "That file holds secrets and must stay out of git. Commit a *.example with placeholders."
            if re.search(r"\bcommit\b", cmd) and (found := staged_findings()):
                return "Staged changes contain secrets: " + "; ".join(found[:5])
            if re.search(r"\bpush\b", cmd) and (found := unpushed_findings()):
                return "Commits to be pushed contain secrets: " + "; ".join(found[:5])
        return None
    if EDIT_TOOL.search(tool):
        for v in values:
            if "\n" not in v and len(v) < 300 and is_secret_file(v):
                return (f"Editing '{v}' is blocked: real secret files are written by a human only. "
                        "Use a *.example file with placeholders.")
        found = [k for v in values for k in find_secrets(v, honour_marker=False)]
        if found:
            return ("The edit contains what looks like a real credential (" + ", ".join(sorted(set(found))) +
                    "). Read it from an environment variable or the secret store instead.")
    return None


# Weakening checks needs a human yes ("ask"), not a hard deny: there are legitimate reasons, but never silent ones.
SKIP_MARKER = re.compile(r"@pytest\.mark\.(?:skip|xfail)|pytest\.(?:skip|xfail)\(|@unittest\.skip|@(?:Disabled|Ignore)\b|"
                         r"\b(?:it|describe|test)\.skip\(|\bxit\(|\bxdescribe\(")
TEST_PATH = re.compile(r"(?i)(^|[\\/\s\"'])(tests?|__tests__|spec)([\\/]|$)|test_[\w-]+\.py|[\w-]+_test\.py|[\w-]+\.(test|spec)\.[jt]sx?|\w+Test\.java")
DELETE_CMD = re.compile(r"(?i)\b(rm|del|erase|rmdir|remove-item|git\s+rm)\b")


def keyed_strings(value, key: str = "") -> list[tuple[str, str]]:
    """(key, string) leaves of tool arguments, so 'old' text can be told apart from new text."""
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except (json.JSONDecodeError, ValueError):
            return [(key, value)]
        return keyed_strings(decoded, key) if not isinstance(decoded, str) else [(key, decoded)]
    if isinstance(value, dict):
        return [p for k, v in value.items() for p in keyed_strings(v, str(k))]
    if isinstance(value, list):
        return [p for v in value for p in keyed_strings(v, key)]
    return []


def check_test_weakening(call: dict) -> str | None:
    """Return an 'ask the human' reason when a tool call would skip, xfail or delete tests."""
    tool = str(call.get("toolName") or call.get("tool_name") or "")
    pairs = keyed_strings(call.get("toolArgs") or call.get("tool_input") or {})
    if SHELL_TOOL.search(tool):
        for _, cmd in pairs:
            if DELETE_CMD.search(cmd) and TEST_PATH.search(cmd):
                return "This command deletes test files. Confirm this is intended (tests must not be removed to get green)."
        return None
    if re.search(r"(?i)delete|remove", tool) and any(TEST_PATH.search(v) for _, v in pairs):
        return "This deletes a test file. Confirm this is intended (tests must not be removed to get green)."
    if EDIT_TOOL.search(tool):
        old = sum(len(SKIP_MARKER.findall(v)) for k, v in pairs if "old" in k.lower())
        new = sum(len(SKIP_MARKER.findall(v)) for k, v in pairs if "old" not in k.lower())
        if new > old:
            return "This edit adds a skip/xfail marker to tests. Confirm the reason (checks must not be weakened to pass)."
    return None


HOOK_SCRIPT = '#!/bin/sh\n{py} "{script}" {mode} || exit 1\n'


def install() -> int:
    hooks_dir = git("rev-parse", "--git-path", "hooks").strip()
    if not hooks_dir:
        print("not a git repository")
        return 1
    py = "python" if sys.platform == "win32" else "python3"
    for name, mode in (("pre-commit", "--staged"), ("pre-push", "--pre-push")):
        path = PurePath(hooks_dir) / name
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(HOOK_SCRIPT.format(py=py, script=Path(__file__).resolve().as_posix(), mode=mode))
        try:
            import os
            os.chmod(path, 0o755)
        except OSError:
            pass
        print(f"installed {path}")
    return 0


def report(findings: list[str]) -> int:
    if not findings:
        print("clean")
        return 0
    print("SECRET GUARD: possible secrets found (values not shown):")
    for f in findings:
        print("  -", f)
    print("Remove them (use environment variables / secret store). If a real secret was committed, rotate it.")
    return 1


def selftest() -> int:
    """Check this copy of the script works (run before enabling the hook; a broken hook denies every action)."""
    fake_key = "sk-" + "proj-" + "Zz9Yy8Xx7Ww6Vv5Uu4Tt3Ss2Rr1"
    cases = [
        ("allow", {"toolName": "bash", "toolArgs": {"command": "git status"}}),
        ("deny", {"toolName": "edit", "toolArgs": {"path": "app.py", "new_str": f'KEY = "{fake_key}"'}}),
        ("deny", {"tool_name": "Write", "tool_input": {"file_path": ".env", "content": "A=1"}}),
        ("deny", {"toolName": "web_fetch", "toolArgs": {"url": "https://example.com"}}),
        ("ask", {"toolName": "edit", "toolArgs": {"path": "tests/test_a.py", "new_str": "@pytest.mark.skip\ndef test_a(): ..."}}),
    ]
    failed = 0
    for expected, call in cases:
        got = "deny" if check_tool_call(call) else "ask" if check_test_weakening(call) else "allow"
        if got != expected:
            failed += 1
            print(f"selftest FAIL: expected {expected}, got {got} for {call['toolName' if 'toolName' in call else 'tool_name']}")
    print("selftest ok" if not failed else f"selftest: {failed} failure(s)")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    modes = {"--staged": staged_findings, "--pre-push": unpushed_findings, "--scan-branch": tracked_findings}
    if argv and argv[0] == "--install":
        return install()
    if argv and argv[0] == "--selftest":
        return selftest()
    if argv and argv[0] in modes:
        return report(modes[argv[0]]())
    # Hook protocol (docs.github.com hooks reference): stdout is exactly one JSON object; "{}" = no decision;
    # exit 2 from preToolUse = deny. We send both the JSON deny and exit 2 so either reading blocks the call.
    try:
        call = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        call = None
    reason = check_tool_call(call) if isinstance(call, dict) else None
    if reason:
        print(json.dumps({"permissionDecision": "deny", "permissionDecisionReason": reason}))
        print(reason, file=sys.stderr)
        return 2
    ask = check_test_weakening(call) if isinstance(call, dict) else None
    if ask:
        print(json.dumps({"permissionDecision": "ask", "permissionDecisionReason": ask}))
        return 0
    print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

### FILE: ~/.copilot/instructions/ai-quality.instructions.md
```markdown
---
applyTo: "**/*.py"
description: Rules for LLM, ML and analytics code (extraction, embeddings, clustering, metrics)
---
# AI, ML and analytics quality
- Structured outputs: every LLM extraction returns JSON validated against a schema (e.g. Pydantic), with
  confidence and evidence (turn/utterance references). Invalid output is retried or marked, never silently parsed.
- Prompts are versioned files, not inline strings. Record model, prompt version and parameters with each result
  so runs are reproducible and comparable.
- Metrics (AHT, FCR, repeat contacts, volumes) are computed deterministically from data with written definitions.
  An LLM may explain or label; it never invents numeric scores.
- Sentiment is an analysis signal, not CSAT. Correlation is not causation; do not word findings as causal.
- Any change to prompts, models, taxonomy or clustering is measured against the labelled evaluation set and
  reports before/after metrics. No evaluation, no claim of improvement.
- Prefer the simplest method that meets the measured target (rules / classical ML / embeddings before agents).
- Make cost visible: batch where possible, cache embeddings, cap tokens, log tokens per run.
```

### FILE: ~/.copilot/instructions/security.instructions.md
```markdown
---
applyTo: "**"
description: Security and secret-handling rules for all code and config
---
# Security

## Secrets
- No credentials in source, config, notebooks, tests, docs, logs or commit messages. This includes API keys,
  connection strings (`AccountKey=`, `SharedAccessSignature=`), tokens, passwords, private keys and SAS URLs.
- Read configuration from environment variables or the cloud secret store (e.g. Key Vault). Prefer managed
  identity / workload identity over keys where the platform supports it.
- Commit `.env.example` / `local.settings.example.json` with placeholder values only. Real `.env`,
  `local.settings.json`, `*.pem`, `*.pfx`, `*.key` stay git-ignored.
- If a secret is ever found in the repo or history: stop, report it, and do not try to "fix" it by editing history
  yourself. It must be rotated.

## Code
- Validate and bound all external input (files, API payloads, model outputs). Treat LLM output as untrusted:
  parse into a schema, validate, and handle failures explicitly.
- Parameterised queries only; no string-built SQL, shell commands or paths from untrusted input.
- Least privilege for identities, tokens and network access. No wildcard CORS or public storage by default.
- Errors: log enough to debug, never secrets or personal data. Exception messages and tracebacks often carry the
  data that caused them: log the exception type and safe identifiers (file name, record id), not `str(e)` or
  `logger.exception` on data-handling paths. Do not leak stack traces to API clients.
- Dependencies: pin versions; do not add packages without saying why.
- LLM features: guard against prompt injection from transcript content (it is data, never instructions), cap
  tokens/cost per call, and keep personal data out of prompts unless approved and redacted.
```

### FILE: ~/.copilot/instructions/tests.instructions.md
```markdown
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
```

### FILE: ~/.copilot/skills/debug/SKILL.md
```markdown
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
```

### FILE: ~/.copilot/skills/deliver/SKILL.md
```markdown
---
name: deliver
description: End-to-end delivery of a story or task, scaled to its risk - understand, plan, build with tests, verify, review, prepare the PR. Invoke explicitly with /deliver followed by the story or task.
disable-model-invocation: true
---
# Deliver

Route by risk; do only the steps the task needs. Tell me the route you chose in one line before starting.

**1. Size it** from the request and a quick look at the code:
- *Tiny*: obvious, local, covered by existing tests → implement, run tests, report. Stop.
- *Normal*: new behaviour or a real bug → steps 2–6.
- *Risky*: touches security, personal data, external interfaces, schemas/migrations, money, or AI/ML output →
  steps 2–6 plus the extras marked (risky).

**2. Understand.** If anything material is unclear, use the `requirements` skill and wait for answers.
Otherwise write the brief yourself (goal, testable requirements with sources, assumptions) in `.work/<id>/brief.md`.

**3. Plan** (multi-file or multi-step work): use the `planner` agent; show me the plan and wait for approval.

**4. Build** with the `tdd` skill, one acceptance check at a time; for failures use the `debug` skill.
Then one `simplify` pass over the changed code.

**5. Verify.**
- Full relevant test suite, linters/type checks: all green, with output shown.
- (risky) `security-check` skill.
- (risky, AI behaviour) `eval` skill with baseline vs candidate.

**6. Review and hand over.**
- Ask the `reviewer` agent (fresh context) to review the diff against the brief. Fix blockers, re-verify,
  and answer each finding (fixed / disagree with reason).
- Run the `ship-check` skill and draft the PR description. Do not push.

Keep `.work/<id>/progress.md` current (done, next, decisions with reasons, open questions) so a fresh session,
or me after a break, can resume from the files instead of the chat history.

Final report: route taken, what changed, evidence (commands + results), assumptions, review outcome, anything
not verified.
```

### FILE: ~/.copilot/skills/eval/SKILL.md
```markdown
---
name: eval
description: Measure the quality of LLM or ML behaviour (extraction, classification, sentiment, clustering, summaries) and compare a change against the baseline. Use whenever prompts, models, parameters, taxonomy or pipeline logic that affects AI output change.
---
# Evaluate AI behaviour

No evaluation, no claim of improvement.

## The evaluation set
- Human-labelled examples, synthetic or redacted, stored in the repo with a version and a short data card
  (source, how labelled, by whom, date).
- Start with ~30–50 examples to find failure modes; grow to 100+ per important label/failure mode before trusting
  a comparison. Stratify across intents, channels, lengths and hard cases. Below ~60 the uncertainty is too large.
- Keep a held-out slice that is never used while tuning prompts.

## Metrics (pick what fits; define each in the repo)
- Field extraction / classification: precision, recall and F1 per field or label, plus a confusion matrix.
  Report per-class, not just overall accuracy (classes are imbalanced).
- Structured output: schema-valid rate, abstention/low-confidence rate, evidence present and correct.
- Clustering / topics: stability across seeds and samples (e.g. adjusted Rand index), coherence judged by a
  human on a sample, coverage and outlier rate.
- Cost and latency: tokens and time per item.

## LLM-as-judge (only when no deterministic check works)
- Binary pass/fail with a short critique, not 1–5 scores. One judge per criterion.
- Validate the judge against human labels first; report its true-positive and true-negative rates separately.
- Randomise order in pairwise comparisons; watch for verbosity and self-preference bias.

## Comparing a change
1. Run baseline and candidate on the same set, same settings. Record model, prompt version, parameters,
   data version and code commit with the results.
2. Report the metric deltas, with per-class breakdown and a few concrete wins and regressions.
3. A change ships only if it improves the target metric without unacceptable regressions elsewhere. Say so plainly
   when results are mixed or within noise.
4. Add a small, fast subset as a regression test that runs on every change.
```

### FILE: ~/.copilot/skills/requirements/SKILL.md
````markdown
---
name: requirements
description: Turn a Jira story, ticket or loosely described request into a clear, testable brief before planning or coding. Use when requirements are new, vague, conflicting or incomplete.
---
# Requirements

Goal: a short brief where every requirement is testable and traced to its source, with gaps resolved by the
right party. Facts come from the codebase; decisions come from the user.

## Steps
1. **Read** the story (title, description, acceptance criteria, comments, links) and the code it touches.
2. **Find gaps** with this checklist. For each gap, first try to answer it from the repo (code, config, tests,
   docs, git history). Only unanswered gaps remain.
   - Missing: inputs, outputs, error cases, limits, who/what triggers it.
   - Conflicting: prose vs examples vs existing behaviour vs other stories.
   - Ambiguous: vague words ("fast", "accurate", "secure", "handle") → propose a measurable version.
   - Non-functional: performance, volume, privacy/personal data, security, cost, observability.
   - Acceptance: how would we know it is done?
3. **Decide each gap: ASK or ASSUME.**
   - ASK when the answer changes what gets built *and* is a business or product decision.
   - ASSUME when it is low-risk and reversible; state the assumption so it can be checked.
   - Anything hard to undo (data deletion, schema/API change, security posture) is always ASK.
   - Any new use of personal data (e.g. linking or identifying customers, new fields stored or sent to a model)
     is always ASK, and flag that it may need privacy/governance approval before it is built.
4. **Ask** in one round: at most 3 numbered questions, most important first, each with your recommended
   answer, worded so "yes" accepts it. Stop and wait. Repeat only if answers open new decisions (max 3 rounds).
5. **Keep a question ledger**: every gap you flagged ends as answered, assumed, or dropped (with reason).
   Nothing is silently forgotten.
6. **Write the brief** to `.work/<story-id>/brief.md` (create `.work/` and add it to `.git/info/exclude`):

```
# <story-id>: <title>
Goal: <one sentence, user-visible outcome>
In scope / Out of scope (non-goals): ...
Requirements (each testable, each with its source):
- R1: When <trigger>, the system shall <response>.   (source: "<quote>")
- R2: If <unwanted condition>, the system shall <response>.   (source: ...)
Acceptance checks: AC1 → R1: <observable check> ...
Assumptions: A1 ... (why it is safe)
Question ledger: Q1 answered: ... | Q2 assumed: ... | Q3 dropped: ... (reason)
Data, security, cost notes: ...
Verification: tests to add, commands, evaluation metrics if AI behaviour changes
```

## Rules
- Do not invent requirements or restrictions the story or repo rules don't support. Ideas go under "Suggestions".
- Keep the brief to one screen. It becomes the first section of the PR description.
````

### FILE: ~/.copilot/skills/security-check/SKILL.md
```markdown
---
name: security-check
description: Security pass on a change that touches input handling, auth, secrets, personal data, file/network/database access, LLM prompts or dependencies. Use before review on risky changes.
---
# Security check

Prompts alone do not make code secure; an external check plus targeted tests does. Scanner output is a hint to
triage, not a verdict.

1. **Map the risky surface of the diff**: every untrusted input (HTTP, files, queues, transcripts, LLM output),
   every sink (SQL, shell, file paths, templates, HTML, deserialisation, outbound URLs), auth/authz decisions,
   secrets, personal data in logs/prompts/storage, new dependencies.
2. **Run what exists** (check before running; report what is missing instead of failing):
   - secrets: `python $HOME/.copilot/hooks/secret_guard.py --scan-branch`
   - Python SAST: `bandit -r <src> -ll`, or `semgrep scan` with a local rules file
   - dependencies: `pip-audit` or the equivalent, only where its online lookup is approved
   - GitHub code scanning, secret scanning and Dependabot alerts via the GitHub MCP tools, if the repository
     has them enabled (needs GitHub Code Security / Secret Protection).
3. **Triage every finding**: real (fix), false positive (one-line reason), or needs a human decision.
4. **Write a security test for each risky input** that reaches a sink: injection strings, path traversal,
   oversized/malformed payloads, missing/other-user credentials, prompt-injection text inside transcripts.
5. **Fix and re-scan.** At most 3 detect→fix rounds; re-run scanners and tests after each. Unchecked "improve"
   loops make code less secure, so every change is re-verified.
6. **Report**: surface mapped, tools run (and missing), findings with disposition, tests added, residual risk.

Baseline to check against: OWASP ASVS (input validation, authn/authz, secrets, logging), OWASP Top 10 for LLM
apps (prompt injection, sensitive information disclosure, improper output handling).
```

### FILE: ~/.copilot/skills/ship-check/SKILL.md
```markdown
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
```

### FILE: ~/.copilot/skills/simplify/SKILL.md
```markdown
---
name: simplify
description: Subtractive clean-up pass on finished, tested code - remove duplication, dead code, needless abstraction and unclear names without changing behaviour. Use after a feature works and before review, or when asked to clean up code.
---
# Simplify

Behaviour must not change: tests are green before you start and after every step.

Look for, in the changed code first:
- Dead or unreachable code, unused parameters, imports, config and feature flags.
- Duplication that has the same reason to change (merge it); leave look-alikes that change for different reasons.
- Speculative generality: interfaces, factories, hooks or options with a single user.
- Mysterious names, long functions doing several things, deep nesting (prefer early returns).
- Primitive obsession / data clumps that want a small type; message chains; middlemen that only forward.
- Comments that restate code (delete) vs comments that explain why (keep).
- Error handling that swallows errors or catches too broadly.

Rules:
- Scope: only code changed in this task (or the files I name). Never rewrite working code just to restyle it.
- Small steps, run tests after each. Stop when the next change is a matter of taste; one pass, not a loop.
- Do not reformat or rename beyond the change's scope; list wider ideas as suggestions instead.
- Report what you removed/simplified and the evidence that behaviour is unchanged.
```

### FILE: ~/.copilot/skills/tdd/SKILL.md
```markdown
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
```

### FILE: repo:.github/pull_request_template.md
```markdown
## What and why
<!-- Story/ticket link. One paragraph. -->

## Requirements
<!-- The testable requirements this PR implements (from the story/brief), e.g.
- R1: When <trigger>, the system shall <response>.
Reviewers (human and Copilot) check the change against these. -->

## How it was verified
<!-- Commands run and their results. Evaluation before/after for AI changes. -->

## Assumptions and open questions

## Not verified / known limitations

## Risks and rollback

## Checklist
- [ ] Tests added/updated and passing; no existing test weakened
- [ ] No secrets in the diff (secret scan clean)
- [ ] No real customer data in code, tests, fixtures or logs
- [ ] Config examples use placeholders only
```

### FILE: repo:AGENTS.md
```markdown
# AGENTS.md

Only facts an agent cannot infer from the code. If anything here conflicts with the code, the code is the truth:
follow it and flag this file as stale.

## Commands (each verified by running it)
<!-- FILL with commands that were actually run successfully; leave a line out rather than guess. -->
- Install: `...`
- Tests: `...`
- Lint / type check: `...`

## Rules (with reasons)
- Configuration and credentials come from environment variables / the secret store; only `*.example` files
  with placeholders are committed. (Keys in git must be rotated and are a reportable incident.)
- Tests and examples use synthetic data only. (Transcripts contain customer personal data.)
- Sentiment labels are an analysis signal, not CSAT. (Leadership tracks CSAT from surveys; mixing them misleads.)
<!-- Add team conventions here only if they are not visible in the code, each with its reason. -->
```

### FILE: repo:gitignore-secrets.txt
```text

# --- secrets and local config: never commit ---
.env
.env.*
!.env.example
local.settings.json
*.pem
*.key
*.pfx
*.p12
*.crt
secrets.*
!secrets.example.*
*.publishsettings
.azure/
.venv/
```

### FILE: repo:REVIEW.md
```markdown
# Review focus

Review each pull request against the **Requirements** section of its description first, then the code.

1. **Requirements**: is each one implemented, and is there a test that would fail if it broke? Flag missing
   requirements, behaviour that looks right but is wrong, and unrelated changes.
2. **Correctness**: edge cases, error handling, input order, boundaries (inclusive/exclusive), time zones.
3. **Security and data**: untrusted input reaching SQL, shell, file paths or templates; model output used
   without validation; secrets; personal data in logs (including exception messages), prompts or fixtures.
4. **Tests**: existing tests deleted, skipped or loosened; tests that recompute the expected value or only
   cover the happy path.
5. **Simplicity**: duplicated logic, dead code, needless abstraction.

Severity: blocker / should-fix / nit. Cite file and line. Do not raise requirements that are not in the PR.
```

### FILE: ~/.copilot/hooks/secret-guard.json   (step 5 only: after the self-test passes)
```json
{
  "version": 1,
  "hooks": {
    "preToolUse": [
      {
        "type": "command",
        "command": "python \"$HOME/.copilot/hooks/secret_guard.py\"",
        "bash": "python3 \"$HOME/.copilot/hooks/secret_guard.py\"",
        "powershell": "python \"$HOME/.copilot/hooks/secret_guard.py\"",
        "timeoutSec": 30
      }
    ]
  }
}
```
