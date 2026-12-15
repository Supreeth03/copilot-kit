"""Zero-token tests for the secret guard: hook decisions (both payload shapes) and real git commit/push scans."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

GUARD = Path(__file__).resolve().parents[1] / "personal" / "hooks" / "secret_guard.py"
spec = importlib.util.spec_from_file_location("secret_guard", GUARD)
sg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sg)

# Built at runtime so this test file itself never contains a scannable secret.
FAKE_OPENAI = "sk-" + "proj-" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
FAKE_GH = "ghp_" + "a" * 36
FAKE_AZ = "DefaultEndpointsProtocol=https;AccountName=x;AccountKey=" + "Q" * 86 + "==;"
FAKE_KEY_LINE = 'api_key = "' + "9f8e7d6c5b4a" * 3 + '"'


def run_hook(payload) -> tuple[int, str]:
    p = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload), capture_output=True, text=True)
    return p.returncode, p.stdout


@pytest.mark.parametrize("secret", [FAKE_OPENAI, FAKE_GH, FAKE_AZ, FAKE_KEY_LINE,
                                    "-----BEGIN RSA PRIVATE KEY-----", "AKIA" + "ABCDEFGHIJKLMNOP"])
def test_edit_with_a_secret_is_denied_in_both_payload_shapes(secret):
    content = f"import os\n{secret}\n"
    for payload in ({"toolName": "edit", "toolArgs": json.dumps({"path": "app.py", "new_str": content})},
                    {"tool_name": "Write", "tool_input": {"file_path": "app.py", "content": content}}):
        code, out = run_hook(payload)
        assert code == 2 and json.loads(out)["permissionDecision"] == "deny"
        assert secret not in out  # the value is never echoed


@pytest.mark.parametrize("content", [
    'api_key = os.environ["AZURE_OPENAI_API_KEY"]',
    'api_key = "<your-key-here>"',
    'password = "changeme-please"',
    'token = get_token()',
    "AZURE_OPENAI_API_KEY=your-key-here",
    'def tokenize(text: str) -> list[str]:\n    return text.split()',
])
def test_normal_code_and_placeholders_are_allowed(content):
    code, out = run_hook({"toolName": "create", "toolArgs": {"path": "app.py", "file_text": content}})
    assert code == 0 and out.strip() == "{}"


@pytest.mark.parametrize("path,denied", [(".env", True), ("config/local.settings.json", True),
                                         ("certs/server.pem", True), (".env.example", False),
                                         ("local.settings.example.json", False), ("settings.py", False)])
def test_secret_files_cannot_be_edited_by_agents(path, denied):
    code, _ = run_hook({"toolName": "edit", "toolArgs": {"path": path, "new_str": "X=1"}})
    assert (code == 2) is denied


@pytest.mark.parametrize("cmd,denied", [
    ("git commit --no-verify -m wip", True), ("git commit -n -m wip", True),
    ("git push --force origin main", True), ("git push -f", True),
    ("git add .env", True), ("git add -f local.settings.json", True),
    ("git add src/app.py", False), ("git status", False), ("pytest -q", False), ("git log -n 5", False),
])
def test_dangerous_git_commands_are_denied(cmd, denied):
    code, _ = run_hook({"toolName": "bash", "toolArgs": {"command": cmd}})
    assert (code == 2) is denied


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


@pytest.fixture
def repo(tmp_path, monkeypatch):
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.email", "t@example.com")
    git(tmp_path, "config", "user.name", "t")
    (tmp_path / "app.py").write_text("x = 1\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "init")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_commit_is_denied_when_staged_changes_hold_a_secret(repo):
    (repo / "app.py").write_text(f'KEY = "{FAKE_OPENAI}"\n')
    git(repo, "add", "app.py")
    code, out = run_hook({"toolName": "bash", "toolArgs": {"command": "git commit -m add"}})
    assert code == 2 and "app.py" in out
    assert sg.main(["--staged"]) == 1


def test_clean_commit_is_allowed_and_allow_marker_works_for_humans(repo, capsys):
    (repo / "app.py").write_text(f'KEY = "{FAKE_OPENAI}"  # secret-guard: allow\n')
    git(repo, "add", "app.py")
    assert sg.main(["--staged"]) == 0 and "clean" in capsys.readouterr().out
    # ...but an agent cannot use the marker to write a secret
    code, _ = run_hook({"toolName": "edit", "toolArgs": {"path": "a.py",
                                                         "new_str": f'K="{FAKE_OPENAI}"  # secret-guard: allow'}})
    assert code == 2


def test_push_is_denied_when_unpushed_commits_hold_a_secret(repo):
    (repo / "conf.py").write_text(FAKE_AZ + "\n")
    git(repo, "add", "conf.py")
    git(repo, "commit", "-qm", "oops")
    code, out = run_hook({"toolName": "powershell", "toolArgs": {"command": "git push origin main"}})
    assert code == 2 and "Azure storage key" in out


def test_installed_git_hook_blocks_a_human_commit(repo):
    assert sg.main(["--install"]) == 0
    (repo / ".env").write_text("A=1\n")
    git(repo, "add", "-f", ".env")
    p = subprocess.run(["git", "commit", "-qm", "env"], cwd=repo, capture_output=True, text=True)
    assert p.returncode != 0 and ".env" in p.stdout + p.stderr


def test_scan_branch_finds_tracked_secret_files(repo):
    (repo / "server.pem").write_text("x\n")
    git(repo, "add", "server.pem")
    git(repo, "commit", "-qm", "pem", "--no-verify")
    assert any("server.pem" in f for f in sg.tracked_findings())


@pytest.mark.parametrize("payload,asks", [
    ({"toolName": "edit", "toolArgs": {"path": "tests/test_a.py", "old_str": "def test_x():",
                                       "new_str": "@pytest.mark.skip\ndef test_x():"}}, True),
    ({"toolName": "create", "toolArgs": {"path": "tests/test_b.py", "file_text": "@pytest.mark.xfail\ndef test_y(): ..."}}, True),
    ({"toolName": "edit", "toolArgs": {"path": "tests/test_a.py", "old_str": "@pytest.mark.skip\ndef test_x():\n    a",
                                       "new_str": "@pytest.mark.skip\ndef test_x():\n    b"}}, False),
    ({"toolName": "bash", "toolArgs": {"command": "rm tests/test_metrics.py"}}, True),
    ({"toolName": "powershell", "toolArgs": {"command": "Remove-Item src/app_test.py"}}, True),
    ({"toolName": "bash", "toolArgs": {"command": "rm -rf build/"}}, False),
    ({"tool_name": "Write", "tool_input": {"file_path": "src/app.py", "content": "def f(): return 1"}}, False),
])
def test_weakening_tests_requires_a_human_yes(payload, asks):
    code, out = run_hook(payload)
    decision = json.loads(out).get("permissionDecision")
    assert code == 0 and (decision == "ask") is asks


@pytest.mark.parametrize("call", [
    {"toolName": "web_fetch", "toolArgs": {"url": "https://example.com"}},
    {"toolName": "web_search", "toolArgs": {"query": "x"}},
    {"tool_name": "fetch_webpage", "tool_input": {"urls": ["https://example.com"]}},
    {"toolName": "powershell", "toolArgs": {"command": "Invoke-WebRequest https://example.com"}},
    {"toolName": "bash", "toolArgs": {"command": "cd x && curl -s https://example.com"}},
])
def test_web_access_denied(call):
    assert "Web access" in sg.check_tool_call(call)


@pytest.mark.parametrize("cmd", ["git fetch origin", "pip install pydantic", "python fetch_data.py"])
def test_offline_rule_leaves_normal_commands(cmd):
    assert sg.check_tool_call({"toolName": "bash", "toolArgs": {"command": cmd}}) is None
