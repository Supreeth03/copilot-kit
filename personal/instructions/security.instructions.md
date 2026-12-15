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
