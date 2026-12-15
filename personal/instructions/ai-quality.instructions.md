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
