# #62: outer size 0 on hidden pages (TELLS A12)

## What changed
- `TELLS.md`: new row **A12**. `outerWidth/outerHeight` can read `[0,0]` on a headful page while the inner size stays correct, which looks headless (A4: `outer > inner` fails). There are two forms:
  - (a) A document created while its page is hidden reports `[0,0]` for its whole life. Seen with the screen locked: every reload or navigation after the first load, in every window state tested.
  - (b) A visible page reported `[0,0]` once at first, then `[1200,1546]` 160 ms later in the same document.
  A10 and the `env.headless.traits` coverage row point to A12.
- `DECISIONS.md`: no abx change. abx neither reads nor sets window size. Patching it or emulating window bounds would be a worse tell (B4/B7) and would need a new CDP method. Keeping the window visible covers form (a) only.
- No code or test changes.

## Proof
- Form (a): `r1-coder/research.txt` and its raw probe log `r1-coder/research/probe-log.jsonl`. The reviewer checked them per document in `r1-review/claims-crosscheck.txt`.
- Form (b): `../16-local-probes/r1-verifier/outer-integration-stale.txt` lines 1-2.
- Unit suite green, tests untouched: `rvf1-coder/unit.txt`, `rvf1-coder/test-diff.txt`.

## Unproven / not-exercised
- An occluded but unminimised window with the screen **unlocked**. Every run was on a locked screen (`screen-state.txt` = `com.apple.loginwindow`), so occlusion cannot be told apart from the lock.
- Whether a later document loaded while visible gets its real size back, and how often and how long form (b) happens.
- Integration and main-vs-branch runs: not-exercised, because this is a docs-only change.

## Deferred
- **#98** (`needs-user`, Follow-up to #62): the unlocked-occlusion question, with the one command to run (`uv run --project abx python evidence/issues/62-outer-zero-hidden/r1-coder/research_outer.py <outdir>`), plus form (b). Review nits R4 and R5 (cleanup and document ids in the research script) apply when that script is next run for #98.

## Decisions made without you
- No abx mitigation for A12 (`DECISIONS.md`). Undo: delete the A12 row.
- The unlocked-screen question goes to the `needs-user` tracker #98, so this PR can close #62.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof 3: occluded but unminimised window on an UNLOCKED screen reports outer=0?"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) | pass | `r1-coder/unit.txt` |
| tests untouched (git diff origin/main -- abx/tests stealth-check/t_abx.py is empty; docs-only, no tests commit) | pass | `r1-coder/test-diff.txt` |
| issue proof 1: TELLS.md row for outer=0 on hidden pages (A12, cross-referenced from A4/A10 and the coverage table) | pass | `r1-coder/docs-diff.txt` |
| issue proof 2: research run, throwaway Chrome on 9348 + local probe site, outer/inner/vis/focus per window state (fresh, reload, navigate, background tab, minimised, covered by a second window, each undone) | pass | `r1-coder/research.txt` |
| issue proof 3: occluded but unminimised window on an UNLOCKED screen reports outer=0? | not-exercised | screen-state.txt shows com.apple.loginwindow (screen locked): every page was hidden, so the covered-window rows in research.txt cannot separate occlusion from the lock. Needs one run of research_outer.py on an unlocked screen. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof (INTENT Done-when 3): occluded, unminimised window on an UNLOCKED screen", "integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 2, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch (cd abx && uv run pytest -q): 191 passed | pass | `r1-review/unit.txt` |
| tests untouched (git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py empty) | pass | `r1-review/test-diff.txt` |
| diff scope: no abx/, stealth-check/ or skills/ change, so no new CDP method in abx and no allowlist change | pass | `r1-review/diff-scope.txt` |
| issue proof (INTENT Done-when 1+2): TELLS row exists and research.txt matches the raw probe log per document | pass | `r1-review/claims-crosscheck.txt` |
| issue proof (INTENT Done-when 3): occluded, unminimised window on an UNLOCKED screen | not-exercised | ../r1-coder/screen-state.txt and screen-state.txt both com.apple.loginwindow (screen locked); every page in research.txt is hidden after the first document, so occlusion cannot be separated from the lock |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only PR: diff-scope.txt shows no abx/stealth-check/skills change; reviewer role does not run lane A |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt) |

Findings:
- **R1** (should-fix) A12 describes the tell as 'whenever the page's document was created while the page was hidden', says the integration-run [0,0] happened 'before its window is shown', says the value 'stays 0 ... until the next document', and DECISIONS gives 'keep the agent window visible while pages load' as the mitigation. The cited raw file contradicts this: in outer-integration-stale.txt the SAME document (probe pid dc9ig9iq) reports outer [0,0] with visibilityState=visible, then [1200,1546] 160 ms later, still visible. So there is a second form of the tell: a transient 0 on a visible page at first script run that recovers inside the document. The row misattributes it to hidden state, and the stated mitigation does not cover it. A future reader would wrongly conclude a visible window is safe. — claims-crosscheck.txt (last block: outer-integration-stale.txt lines 1-2, same pid, vis visible, [0,0] then [1200,1546])
- **R2** (should-fix) The PR closes #62 but the issue's own open question (occluded, unminimised window on an unlocked screen) is only 'proposed as a needs-user follow-up', with no issue number. Merging closes the only tracker for that question. The merge rule needs deferred items in ONE follow-up issue cited in REPORT.md and the PR body. REPORT.md does not exist yet either. — gh pr view 97 body: 'Closes #62 (partly: the unlocked-screen occlusion question is not-exercised ...)'; DECISIONS.md:152-153 'proposed as a `needs-user` follow-up'; evidence/issues/62-outer-zero-hidden/ has no REPORT.md

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof 3: occluded, unminimised window on an UNLOCKED screen", "integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 191 passed | pass | `rvf1-coder/unit.txt` |
| tests untouched (git diff origin/main -- abx/tests stealth-check/t_abx.py empty) | pass | `rvf1-coder/test-diff.txt` |
| issue proof 1+2: TELLS A12 row, now split into (a) hidden-at-creation and (b) transient-while-visible, each citing its raw file | pass | `rvf1-coder/docs-diff.txt` |
| issue proof 3: occluded, unminimised window on an UNLOCKED screen | not-exercised | screen-state.txt is com.apple.loginwindow (screen locked); deferred to needs-user tracker #98 (followup-issue-98.json) |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only change: diff-scope.txt lists no abx/, stealth-check/ or skills/ file |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt) |
