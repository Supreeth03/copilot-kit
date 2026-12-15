---
name: simplify
description: Subtractive clean-up pass on finished, tested code - remove duplication, dead code, needless abstraction and unclear names without changing behaviour. Use after a feature works and before review, or when asked to clean up code.
---
# Simplify

Behaviour must not change: tests are green before you start and after every step.

Look for, in the changed code first:
- Dead or unreachable code, unused parameters, imports, config and feature flags.
- Duplication that has the same reason to change (merge it); leave look-alikes that change for different reasons.
- Speculative generality: interfaces, factories, hooks or options with a single user.
- Mysterious names, long functions doing several things, deep nesting (prefer early returns).
- Primitive obsession / data clumps that want a small type; message chains; middlemen that only forward.
- Comments that restate code (delete) vs comments that explain why (keep).
- Error handling that swallows errors or catches too broadly.

Rules:
- Scope: only code changed in this task (or the files I name). Never rewrite working code just to restyle it.
- Small steps, run tests after each. Stop when the next change is a matter of taste; one pass, not a loop.
- Do not reformat or rename beyond the change's scope; list wider ideas as suggestions instead.
- Report what you removed/simplified and the evidence that behaviour is unchanged.
