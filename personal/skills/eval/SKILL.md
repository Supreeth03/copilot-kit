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
