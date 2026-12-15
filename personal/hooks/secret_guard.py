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
