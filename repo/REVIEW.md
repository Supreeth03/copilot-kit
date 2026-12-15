# Review focus

Review each pull request against the **Requirements** section of its description first, then the code.

1. **Requirements**: is each one implemented, and is there a test that would fail if it broke? Flag missing
   requirements, behaviour that looks right but is wrong, and unrelated changes.
2. **Correctness**: edge cases, error handling, input order, boundaries (inclusive/exclusive), time zones.
3. **Security and data**: untrusted input reaching SQL, shell, file paths or templates; model output used
   without validation; secrets; personal data in logs (including exception messages), prompts or fixtures.
4. **Tests**: existing tests deleted, skipped or loosened; tests that recompute the expected value or only
   cover the happy path.
5. **Simplicity**: duplicated logic, dead code, needless abstraction.

Severity: blocker / should-fix / nit. Cite file and line. Do not raise requirements that are not in the PR.
