"""Check the kit, then bundle it into one BOOTSTRAP.md prompt that makes Copilot install and adapt every file.

Run: python build_bootstrap.py
Checks (evidence-based limits, see docs/research/02-copilot-setup-evidence.md):
  * skills: folder name == frontmatter name, valid name, description present and <= 1024 chars, body <= 60 lines
    (compact skills beat comprehensive ones), descriptions not near-duplicates (wrong skill would auto-load)
  * agents: name/description present, no Local-harness-only fields (handoffs, agents, argument-hint)
  * always-on files stay short (instruction count degrades compliance)
  * no wording that does not belong in a client environment; no secret-looking values anywhere
"""
import re
import sys
from itertools import combinations
from pathlib import Path

KIT = Path(__file__).resolve().parent
FORBIDDEN = re.compile(r"(?i)\b(beginner|novice|learning to|new to (coding|programming|github)|junior|inexperienced)\b")
SKILL_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LOCAL_ONLY = ("handoffs", "agents", "argument-hint")
MAX_SKILL_LINES, MAX_ALWAYS_ON_LINES = 60, 70

sys.path.insert(0, str(KIT / "personal" / "hooks"))
import secret_guard  # noqa: E402  (reuse the same detector the hook uses)


def frontmatter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip("\"'")
    return meta, m.group(2)


def words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 3}


def check() -> list[str]:
    problems = []
    descs = {}
    for skill in sorted((KIT / "personal" / "skills").glob("*/SKILL.md")):
        meta, body = frontmatter(skill.read_text(encoding="utf-8"))
        folder = skill.parent.name
        if meta.get("name") != folder or not SKILL_NAME.match(folder) or len(folder) > 64:
            problems.append(f"skill {folder}: name must match folder and be lowercase-hyphenated")
        d = meta.get("description", "")
        if not d or len(d) > 1024:
            problems.append(f"skill {folder}: description missing or > 1024 chars")
        if len(body.strip().splitlines()) > MAX_SKILL_LINES:
            problems.append(f"skill {folder}: body over {MAX_SKILL_LINES} lines; keep skills compact")
        descs[folder] = words(d)
    for (a, wa), (b, wb) in combinations(descs.items(), 2):
        if wa and wb and len(wa & wb) / len(wa | wb) > 0.5:
            problems.append(f"skills {a} and {b}: descriptions overlap too much")
    for agent in sorted((KIT / "personal" / "agents").glob("*.agent.md")):
        meta, _ = frontmatter(agent.read_text(encoding="utf-8"))
        if not meta.get("name") or not meta.get("description"):
            problems.append(f"agent {agent.name}: name and description are required")
        problems += [f"agent {agent.name}: '{k}' is ignored by the Copilot harness" for k in LOCAL_ONLY if k in meta]
    for always_on in (KIT / "personal" / "copilot-instructions.md", KIT / "repo" / "AGENTS.md"):
        n = len(always_on.read_text(encoding="utf-8").splitlines())
        if n > MAX_ALWAYS_ON_LINES:
            problems.append(f"{always_on.name}: {n} lines; always-on files must stay under {MAX_ALWAYS_ON_LINES}")
    for f in files():
        text = f[1].read_text(encoding="utf-8")
        problems += [f"{f[0]}: client-inappropriate wording '{m.group(0)}'" for m in FORBIDDEN.finditer(text)]
        problems += [f"{f[0]}: secret-looking value ({k})" for k in secret_guard.find_secrets(text, False)]
    return problems


HEADER = """Set up my GitHub Copilot customisation. Two parts: my personal files (all repositories) and a minimal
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
"""


HOOK_JSON = Path("hooks") / "secret-guard.json"


def files() -> list[tuple[str, Path]]:
    """Files in bundle order. The hook JSON goes last: it must only be enabled after the script is verified."""
    out = []
    for p in sorted((KIT / "personal").rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.relative_to(KIT / "personal") != HOOK_JSON:
            out.append(("~/.copilot/" + p.relative_to(KIT / "personal").as_posix(), p))
    for p in sorted((KIT / "repo").rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            out.append(("repo:" + p.relative_to(KIT / "repo").as_posix(), p))
    out.append(("~/.copilot/" + HOOK_JSON.as_posix() + "   (step 5 only: after the self-test passes)",
                KIT / "personal" / HOOK_JSON))
    return out


def main() -> int:
    problems = check()
    if problems:
        print("Kit check failed:\n  " + "\n  ".join(problems))
        return 1
    parts = [HEADER]
    for target, src in files():
        text = src.read_text(encoding="utf-8")
        lang = {".py": "python", ".json": "json", ".md": "markdown"}.get(src.suffix, "text")
        fence = "````" if "```" in text else "```"
        parts.append(f"\n### FILE: {target}\n{fence}{lang}\n{text.rstrip()}\n{fence}\n")
    out = KIT / "BOOTSTRAP.md"
    out.write_text("".join(parts), encoding="utf-8")
    text = out.read_text(encoding="utf-8")
    print(f"kit check passed; wrote {out.name} ({len(text):,} chars, {len(text.splitlines())} lines, {len(files())} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
