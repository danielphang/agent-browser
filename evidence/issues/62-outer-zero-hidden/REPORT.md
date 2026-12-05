# #62: outer size 0 on hidden pages (TELLS A12)

Closes #62.

## What changed
- `TELLS.md`: new row **A12**. `outerWidth/outerHeight` can read `[0,0]` on a headful page while the inner size stays correct. That looks headless (A4's `outer > inner` check fails). There are two forms:
  - (a) A document created while its page is hidden reports `[0,0]` for its whole life. Seen with the screen locked: every reload or navigation after the first load, in every window state tested.
  - (b) A visible page reads `[0,0]` within 20 ms of document start, then its real size at its next read. Seen repeatedly: 35 of 564 early reads in 116 saved `t_abx.py` probe logs. The A4 check in `t_abx.py` reads only the latest row per document (pid), so it does not catch this form.
  A4, A10 and the `env.headless.traits` coverage row now point to A12.
- `DECISIONS.md`: no abx change. abx neither reads nor sets window size. Patching it or emulating window bounds would be a worse tell (B4/B7) and would need a new CDP method. Keeping the window visible covers form (a) only.
- No code or test changes. The branch was already on `origin/main` (6137f0d), so no rebase was needed (`gatekeeper/rebase-state.txt`).

## Proof
- Form (a): `r1-coder/research.txt` and its raw probe log `r1-coder/research/probe-log.jsonl`. The reviewer checked them per document in `r1-review/claims-crosscheck.txt`.
- Form (b): `r1-verifier/outer-zero-scan.txt` (every saved probe log) and `rf1-coder/repro-timing.txt` (read times, screen state). The counts were reproduced independently in `r2-verifier/v1-independent.txt` and `review3/rescan.txt`.
- The A4 row points to A12: `rvf2-verifier/rv1-check.txt`.

### Gatekeeper checks

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict: 0 blocking, 0 failed checks; last verifier (rvf2-verifier) pass, last reviewer (review3) pass | pass | `gatekeeper/gates.txt` |
| tests untouched (`git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py` empty; non-evidence diff is DECISIONS.md and TELLS.md only) | pass | `gatekeeper/test-diff.txt` |
| full unit suite on the branch, macOS, branch contains origin/main: 474 passed | pass | `gatekeeper/rebased-tests.txt` |
| spot check: rvf2-verifier's `rv1-check.txt` shows the A4 row citing A12 and `P = latest_per_page()` at t_abx.py:1225; review3's `docs-check.txt` shows the undo line and the "latest row" wording its nits describe | pass | `rvf2-verifier/rv1-check.txt`, `review3/docs-check.txt` |

## Unproven / not-exercised
- An occluded but unminimised window with the screen **unlocked**. Every run was on a locked screen (`screen-state.txt` = `com.apple.loginwindow`), so occlusion cannot be told apart from the lock.
- Whether a later document loaded while visible gets its real size back, and how long within its first ~150 ms form (b) lasts.
- Integration and main-vs-branch runs were not exercised, because this is a docs-only change. No focus or launch code is touched.

## Deferred
- **#98** (`needs-user`, Follow-up to #62): the unlocked-occlusion question, with the one command to run (`uv run --project abx python evidence/issues/62-outer-zero-hidden/r1-coder/research_outer.py <outdir>`), plus the duration of form (b). Review nits R3, R4 and R5 (about the research script) apply when that script next runs for #98.
- **#157** (Follow-up to #62): the open wording nits RR1 (incomplete undo line), RR3 ("per page" vs "per document"), RV2, R2-1, R2-2 and V2-1.
- **#156**: the `t_abx.py` A4 check cannot see form (b). Suggested fix: an informational line, not a stricter check.
- Review nit RR2 (REPORT.md and the PR body were stale) is fixed by this report.

## Decisions made without you
- No abx mitigation for A12 (`DECISIONS.md`). Undo: revert the A12 row and the A12 mentions in A4, A10 and `env.headless.traits` (see #157 RR1).
- The unlocked-screen question goes to the `needs-user` tracker #98, so this PR can close #62.
- Merged with docs nits open, before the loop cap. Nits do not need a fix wave under the merge rule. They are tracked in #157 so they are not lost.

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

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run", "issue proof 3: occluded, unminimised window on an UNLOCKED screen"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed: A12 split into (a) hidden-at-creation and (b) transient [0,0] on a visible page, citing outer-integration-stale.txt lines 1-2; mitigation stated as covering (a) only in TELLS and DECISIONS; stale 'before its window is shown' wording gone from TELLS/DECISIONS | pass | `rvf1-verifier/r1-check.txt` |
| R2 fixed: REPORT.md exists with Deferred section citing #98; DECISIONS cites #98 | pass | `rvf1-verifier/r2-check-local.txt` |
| R2 fixed: PR body opens 'Closes #62' and defers open questions to #98; #98 is open, needs-user, titled Follow-up to #62 | pass | `rvf1-verifier/pr97-body.txt` |
| R2 tracker issue #98 state and labels | pass | `rvf1-verifier/issue98.json` |
| unit suite (cd abx && uv run pytest -q): 191 passed | pass | `rvf1-verifier/unit.txt` |
| tests untouched (git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py empty) | pass | `rvf1-verifier/test-diff.txt` |
| fix wave scope: only TELLS.md, DECISIONS.md and evidence changed (no browser behaviour change) | pass | `rvf1-verifier/diff-scope.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only change, diff-scope.txt lists no abx/, stealth-check/ or skills/ file, so browser behaviour unchanged; screen also locked (screen-state.txt = com.apple.loginwindow) |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt) |
| issue proof 3: occluded, unminimised window on an UNLOCKED screen | not-exercised | screen-state.txt = com.apple.loginwindow (locked); deferred to needs-user #98 (issue98.json) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof (INTENT Done-when 3): occluded, unminimised window on an UNLOCKED screen", "integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch head 9a90f46 (cd abx && uv run pytest -q): 191 passed | pass | `r2-review/unit.txt` |
| tests untouched (git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py empty) | pass | `r2-review/test-diff.txt` |
| diff scope: only TELLS.md and DECISIONS.md outside evidence/, so no abx code, no CDP method, no skill/README behaviour change to document | pass | `r2-review/diff-scope.txt` |
| issue proof (INTENT Done-when 1+2): A12 row exists, cross-referenced from A10 and env.headless.traits; form (a) and form (b) claims match research.txt, outer-integration-stale.txt lines 1-2 and outer-repro.txt | pass | `r2-review/claims-check.txt` |
| issue proof (INTENT Done-when 3): occluded, unminimised window on an UNLOCKED screen | not-exercised | screen-state.txt = com.apple.loginwindow (locked) here and in r1-coder; deferred to open needs-user tracker #98 (issue98.json), cited in REPORT.md, DECISIONS.md:153 and the PR body |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only PR (diff-scope.txt): no browser behaviour change; reviewer role does not run lane A |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt) |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "issue proof 3: occluded but unminimised window on an UNLOCKED screen reports 0?"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| rebased onto origin/main 6137f0d (TELLS/DECISIONS conflicts resolved keeping main's text plus the branch's A10/A12 rows and #62 entry); branch diff still 46 files +881/-2, no abx/, stealth-check/ or skills/ file | pass | `r1-verifier/diff-scope.txt` |
| unit suite on the rebased branch (cd abx && uv run pytest -q): 474 passed | pass | `r1-verifier/unit.txt` |
| tests untouched (git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py empty) | pass | `r1-verifier/test-diff.txt` |
| issue proof 1: TELLS A12 row (A4/A10 cross-referenced, coverage row updated) and DECISIONS entry present after rebase; every evidence path they cite exists | pass | `r1-verifier/cited-paths.txt` |
| issue proof 2: research_outer.py re-run by the verifier (throwaway Chrome 9348, local probe 8782): first document real size [1200,1546] and keeps it when hidden; every later reload/navigation [0,0] with inner [1200,1459] in foreground, background tab, minimised, covered, and after restore — same as the coder's research.txt | pass | `r1-verifier/research-branch.txt` |
| main-vs-branch regression run: same research script on a git-archive snapshot of origin/main vs the branch, rows (cond, delay, outer, inner, vis) identical, 47/47, 44 zero rows each | pass | `r1-verifier/main-vs-branch.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only change: diff-scope.txt lists no abx/, stealth-check/ or skills/ file, so browser behaviour is unchanged; screen also locked (screen-state.txt = com.apple.loginwindow) |
| issue proof 3: occluded but unminimised window on an UNLOCKED screen reports 0? | not-exercised | screen-state.txt = com.apple.loginwindow (locked) at 06:09; every page hidden by the lock; deferred to needs-user #98 |

Findings:
- **V1** (should-fix) A12 form (b) is described as seen once (one document, 160 ms) with frequency and duration left open for an unlocked-screen run in #98. The repo's own saved t_abx.py probe logs answer it now and contradict 'once': 35 documents in 31 of 116 integration probe logs report outer=[0,0] with visibilityState=visible, always the document's first post at t=5-19 ms after document start (35 of 564 posts made in the first 20 ms), and every one has the real size at its next post (154-187 ms later; the ~1000 ms cases are just the probe's 1 s post interval). It happens on locked-screen runs too (e.g. 81-not-exercised-status/r1-verifier, screen-state loginwindow), so it does not need an unlocked screen. A reader of the row would treat (b) as a rare oddity, when it is the form an abx-driven visible page hits about 6% of the time for scripts that read outer size at document start. — outer-zero-scan.txt (scan_outer_zero.py output); stealth-check/www/probe.js:157-158 (first post at start, then every 1000 ms)

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-verify-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced: verifier's scan re-run gives the same counts (116 logs, 878 documents, 31 logs / 35 documents with outer=[0,0]) | pass | `rf1-coder/repro-scan.txt` |
| V1 timing and screen claims checked independently: 35 zero reads of 564 reads at t<20 ms, all at t=5-19 ms, none later; logs with a zero document: 15 locked, 3 unlocked (com.anthropic.claudefordesktop frontmost), 13 without screen-state | pass | `rf1-coder/repro-timing.txt` |
| fix: TELLS A12 (b) restated as observed repeatedly with counts, cites outer-zero-scan.txt and repro-timing.txt, notes the A4 check does not catch it; coverage row, DECISIONS #62 entry and REPORT.md match | pass | `rf1-coder/docs-diff.txt` |
| fix: #98 item 2 narrowed to the duration only (body before/after saved; edited via gh issue edit 98) | pass | `rf1-coder/issue-98-body-after.md` |
| unit suite (cd abx && uv run pytest -q): 474 passed | pass | `rf1-coder/unit.txt` |
| tests untouched (git diff origin/main -- abx/tests stealth-check/t_abx.py empty) | pass | `rf1-coder/test-diff.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only change: diff-scope.txt lists only DECISIONS.md and TELLS.md outside evidence/, no abx/, stealth-check/ or skills/ file |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt); the r1-verifier main-vs-branch run still applies |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "issue proof 3: occluded, unminimised window on an UNLOCKED screen"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch already based on origin/main tip 6137f0d (merge-base == origin/main), no rebase needed | pass | `r2-verifier/rebase-state.txt` |
| unit suite on branch HEAD 0342b9d (cd abx && uv run pytest -q): 474 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| tests untouched: git diff origin/main...HEAD and the fix wave 7599bc4..0342b9d -- abx/tests stealth-check/t_abx.py are both empty (no test line to rule in DECISIONS.md) | pass | `r2-verifier/test-diff.txt` |
| fix wave scope: only DECISIONS.md, TELLS.md, REPORT.md and rf1-coder evidence; PR touches only DECISIONS.md and TELLS.md outside evidence/ (no abx/, stealth-check/, skills/, no CDP method) | pass | `r2-verifier/diff-scope.txt` |
| V1 fixed, counts re-run: both scan scripts on HEAD reproduce 116 logs, 878 documents, 35 zero documents in 31 logs, 35 zero of 564 reads at t<20 ms (t=5-19), 0 zero reads later | pass | `r2-verifier/v1-rescan.txt` |
| V1 fixed, independent check (own script): all 35 zero rows visible, all recover; next non-zero read 154-187 ms (n=19) or 998-1004 ms (n=16); no visible zero row after 20 ms; matches TELLS A12 (b), DECISIONS #62 entry, REPORT.md and #98 item 2 wording | pass | `r2-verifier/v1-independent.txt` |
| V1 fixed: 'OBSERVED once' and 'how often' gone from TELLS/DECISIONS/REPORT; every newly cited evidence path exists; A4 check reads latest_per_page as the new text says | pass | `r2-verifier/cited-paths.txt` |
| V1 fixed: #98 item 2 narrowed to the duration only, open, labels needs-user/stealth/unproven | pass | `r2-verifier/issue98.json` |
| issue proof (Done-when 2, form a) re-run end to end: research_outer.py on the branch (throwaway Chrome 9348, stealth-check/www on 8782): first document [1200,1546], every later reload/navigation [0,0] with inner [1200,1459], exit 0 | pass | `r2-verifier/research-branch.txt` |
| main-vs-branch regression run: same research_outer.py on a git-archive snapshot of origin/main 6137f0d vs the branch: 49/49 rows identical (cond, after_s, outer, inner, vis), 44 zero rows each | pass | `r2-verifier/main-vs-branch.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only PR: diff-scope.txt lists no abx/, stealth-check/ or skills/ file, so browser behaviour is unchanged; screen also locked (screen-state.txt = com.apple.loginwindow) |
| issue proof 3: occluded, unminimised window on an UNLOCKED screen | not-exercised | screen-state.txt = com.apple.loginwindow (locked); deferred to open needs-user #98 (issue98.json) |

### review2 — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof (Done-when 3): occluded, unminimised window on an UNLOCKED screen", "integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch is on origin/main (merge-base == origin/main 6137f0d, 0 commits behind); no rebase needed | pass | `review2/rebase-state.txt` |
| unit suite on the branch (cd abx && uv run pytest -q): 474 passed | pass | `review2/unit.txt` |
| tests untouched (git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py empty) | pass | `review2/test-diff.txt` |
| diff scope: only DECISIONS.md and TELLS.md outside evidence/; no abx code, no CDP method, no allowlist or skill change | pass | `review2/diff-scope.txt` |
| issue proof (Done-when 1+2): A12 row present, every evidence path cited by TELLS/DECISIONS exists, and the form (b) counts (116 logs, 35 docs in 31 logs, 35/564 reads <20 ms at 5-19 ms) reproduce on the rebased branch; research.txt shows form (a) as stated | pass | `review2/rescan.txt` |
| issue proof (Done-when 3): occluded, unminimised window on an UNLOCKED screen | not-exercised | screen-state.txt = com.apple.loginwindow (locked); deferred to open needs-user tracker #98, cited in REPORT.md and DECISIONS.md:1064-1066 |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only PR (diff-scope.txt): no browser behaviour change; reviewer is not lane A; screen locked (screen-state.txt) |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt); r1-verifier/main-vs-branch.txt research run still applies |

Findings:
- **RV1** (should-fix) The A4 row still lists 'outer > inner' as checked by t_abx.py 'probe: no headless traits (A4)' with status TESTED, and has no pointer to A12. A12 (TELLS.md:20) itself says that check reads only the latest row per document and so misses form (b), the transient [0,0] at document start seen in about 6% of early reads. A reader landing on A4 sees the outer-size trait as tested and covered. The issue asked for a row cross-referenced to A4/A10, and r1-coder/verdict.json:22 claims the A12 row is 'cross-referenced from A4/A10', but the diff touches only A10 (TELLS.md:18) and the coverage row (TELLS.md:99), not A4. — a4-crossref.txt (A4 row unchanged in the diff, contains no 'A12'; t_abx.py latest_per_page/a4_bad; r1-coder verdict line 22)

### rvf2-coder — coder round 2

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 474 passed, branch 0 commits behind origin/main | pass | `rvf2-coder/unit.txt` |
| tests untouched (git diff origin/main -- abx/tests stealth-check/t_abx.py empty) | pass | `rvf2-coder/test-diff.txt` |
| RV1 fix: TELLS A4 test column now states the outer > inner check reads only each document's latest row and points to A12 | pass | `rvf2-coder/docs-diff.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only change (diff-scope.txt: only TELLS.md, DECISIONS.md and evidence files); screen also locked (screen-state.txt) |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt) |

### rvf2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV1 fixed: TELLS.md A4 row (line 13) now says the outer > inner check reads only each document's latest row, so a transient outer = 0 at document start is not caught, and cites A12; the clause matches the code (P = latest_per_page() at t_abx.py:1225 feeds PG/a4_bad) | pass | `rvf2-verifier/rv1-check.txt` |
| fix wave scope: commit 8551c0c changes only TELLS.md (1 line) plus rvf2-coder evidence; whole PR non-evidence diff is DECISIONS.md and TELLS.md only | pass | `rvf2-verifier/diff-scope.txt` |
| unit suite on branch rebased on origin/main (cd abx && uv run pytest -q): 474 passed, exit 0 | pass | `rvf2-verifier/unit.txt` |
| tests untouched (git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py empty) | pass | `rvf2-verifier/test-diff.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only fix wave: diff-scope.txt lists no abx/, stealth-check/ or skills/ file, so browser behaviour is unchanged; screen also locked (screen-state.txt = com.apple.loginwindow) |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt) |

### review3 — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof (Done-when 3): occluded, unminimised window on an UNLOCKED screen", "integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch contains origin/main (HEAD a47033d, merge-base == origin/main 6137f0d, 0 commits behind); no rebase needed | pass | `review3/rebase-state.txt` |
| unit suite on the branch (cd abx && uv run pytest -q): 474 passed, exit 0 | pass | `review3/unit.txt` |
| tests untouched (git diff origin/main...HEAD -- abx/tests stealth-check/t_abx.py empty) | pass | `review3/test-diff.txt` |
| diff scope: only DECISIONS.md and TELLS.md outside evidence/; no abx code, no CDP method, no allowlist or skill change | pass | `review3/diff-scope.txt` |
| issue proof (Done-when 1+2): A12 row present and cross-referenced from A4, A10 and env.headless.traits; every evidence path cited by the diff exists; form (a) matches research.txt (fresh load real size, kept after hidden; every later document [0,0] in all states); form (b) counts (116 logs, 35 docs in 31 logs, 35/564 reads <20 ms at 5-19 ms, next read 154-187 ms or ~1 s) reproduce | pass | `review3/rescan.txt` |
| issue proof (Done-when 3): occluded, unminimised window on an UNLOCKED screen | not-exercised | screen-state.txt = com.apple.loginwindow (locked); deferred to open needs-user tracker #98 (labels needs-user, stealth, unproven), cited in REPORT.md, PR body and DECISIONS.md:1064-1066 |
| integration run (stealth-check/t_abx.py) | not-exercised | docs-only PR (diff-scope.txt): no browser behaviour change; reviewer is not lane A; screen locked (screen-state.txt) |
| main-vs-branch regression run | not-exercised | no code change to regress (diff-scope.txt) |
