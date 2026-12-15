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
