"""The kit checker must catch each class of problem it claims to (planted faults in a temp copy of the kit)."""
import importlib.util
import shutil
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[1]


def load_builder(root: Path):
    spec = importlib.util.spec_from_file_location(f"bb_{id(root)}", root / "build_bootstrap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def kit(tmp_path):
    root = tmp_path / "kit"
    shutil.copytree(KIT, root, ignore=shutil.ignore_patterns("__pycache__", "tests", "BOOTSTRAP.md"))
    return root


def test_real_kit_passes():
    assert load_builder(KIT).check() == []


def plant(root: Path, rel: str, old: str, new: str):
    p = root / rel
    text = p.read_text(encoding="utf-8")
    assert old in text, f"fixture text not found in {rel}"
    p.write_text(text.replace(old, new, 1), encoding="utf-8")


@pytest.mark.parametrize("rel,old,new,expect", [
    ("personal/skills/tdd/SKILL.md", "name: tdd", "name: TDD", "name must match folder"),
    ("personal/skills/tdd/SKILL.md", "description: Build", "summary: Build", "description missing"),
    ("personal/agents/planner.agent.md", "tools:", "handoffs: x\ntools:", "ignored by the Copilot harness"),
    ("personal/copilot-instructions.md", "# How I work", "# How I work\nI am a beginner.", "client-inappropriate"),
    ("personal/skills/debug/SKILL.md", "# Debug by evidence", "# Debug by evidence\nkey = 'AKIA" + "ABCDEFGHIJKLMNOP'",
     "secret-looking"),
])
def test_planted_faults_are_caught(kit, rel, old, new, expect):
    plant(kit, rel, old, new)
    problems = load_builder(kit).check()
    assert any(expect in p for p in problems), problems


def test_oversized_skill_and_always_on_file_are_caught(kit):
    (kit / "personal/skills/simplify/SKILL.md").write_text(
        (kit / "personal/skills/simplify/SKILL.md").read_text(encoding="utf-8") + "- filler\n" * 80, encoding="utf-8")
    (kit / "repo/AGENTS.md").write_text("x\n" * 100, encoding="utf-8")
    problems = load_builder(kit).check()
    assert any("simplify: body over" in p for p in problems)
    assert any("AGENTS.md: 100 lines" in p for p in problems)


def test_near_duplicate_descriptions_are_caught(kit):
    src = (kit / "personal/skills/debug/SKILL.md").read_text(encoding="utf-8")
    dup = kit / "personal/skills/debug-two"
    dup.mkdir()
    (dup / "SKILL.md").write_text(src.replace("name: debug", "name: debug-two"), encoding="utf-8")
    assert any("overlap too much" in p for p in load_builder(kit).check())


def test_bootstrap_enables_hook_last_and_bundled_script_passes_selftest(tmp_path):
    import re
    import subprocess
    import sys
    assert load_builder(KIT).main() == 0
    text = (KIT / "BOOTSTRAP.md").read_text(encoding="utf-8")
    headers = re.findall(r"^### FILE: (.+)$", text, re.M)
    assert "hooks/secret-guard.json" in headers[-1], "hook JSON must be the last file in the bundle"
    m = re.search(r"### FILE: ~/.copilot/hooks/secret_guard.py\n(`{3,4})python\n(.*?)\n\1\n", text, re.S)
    assert m, "guard script not found in bundle"
    script = tmp_path / "secret_guard.py"
    script.write_text(m.group(2), encoding="utf-8")
    p = subprocess.run([sys.executable, str(script), "--selftest"], capture_output=True, text=True)
    assert p.returncode == 0 and "selftest ok" in p.stdout, p.stdout + p.stderr
