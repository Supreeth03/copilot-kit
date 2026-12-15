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
