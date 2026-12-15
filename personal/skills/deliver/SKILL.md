---
name: deliver
description: End-to-end delivery of a story or task, scaled to its risk - understand, plan, build with tests, verify, review, prepare the PR. Invoke explicitly with /deliver followed by the story or task.
disable-model-invocation: true
---
# Deliver

Route by risk; do only the steps the task needs. Tell me the route you chose in one line before starting.

**1. Size it** from the request and a quick look at the code:
- *Tiny*: obvious, local, covered by existing tests → implement, run tests, report. Stop.
- *Normal*: new behaviour or a real bug → steps 2–6.
- *Risky*: touches security, personal data, external interfaces, schemas/migrations, money, or AI/ML output →
  steps 2–6 plus the extras marked (risky).

**2. Understand.** If anything material is unclear, use the `requirements` skill and wait for answers.
Otherwise write the brief yourself (goal, testable requirements with sources, assumptions) in `.work/<id>/brief.md`.

**3. Plan** (multi-file or multi-step work): use the `planner` agent; show me the plan and wait for approval.

**4. Build** with the `tdd` skill, one acceptance check at a time; for failures use the `debug` skill.
Then one `simplify` pass over the changed code.

**5. Verify.**
- Full relevant test suite, linters/type checks: all green, with output shown.
- (risky) `security-check` skill.
- (risky, AI behaviour) `eval` skill with baseline vs candidate.

**6. Review and hand over.**
- Ask the `reviewer` agent (fresh context) to review the diff against the brief. Fix blockers, re-verify,
  and answer each finding (fixed / disagree with reason).
- Run the `ship-check` skill and draft the PR description. Do not push.

Keep `.work/<id>/progress.md` current (done, next, decisions with reasons, open questions) so a fresh session,
or me after a break, can resume from the files instead of the chat history.

Final report: route taken, what changed, evidence (commands + results), assumptions, review outcome, anything
not verified.
