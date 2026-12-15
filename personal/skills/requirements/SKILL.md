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
