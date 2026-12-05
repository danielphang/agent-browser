# Issue #2: name the covering element and its close button in covered-click errors

**Outcome (burn-down loop 3, gatekeeper): merged at the loop cap. The open should-fix and nit items are deferred to
#151.** Neither the last verifier (`rvf1-verifier`, gate pass) nor the last reviewer (`r2-review`, gate
pass-with-fixes) has a `blocking` finding or a failed check. The reviewer read the final code diff (code head bd25251,
unchanged since). Since the tests commit, tests were only added to, so the test-change rule needs no ruling. The full
unit suite on the rebased branch passed (473), run locally on macOS: `rebased-tests.txt`. All gates and the
gatekeeper's spot checks of the raw files are in `gates.txt`.

## What changed (branch `issue/2-name-covering-dialog`, code head bd25251, based on main c0a39d4)
- `abx/abx/page.py`: a pure function `describe_cover(nodes, hit, target, *, spans, shown)` implements rules R0-R6 of
  the reviewed design (`design.md`, review `l3-design-review/`). It names only (a) what holds the hit point: the hit
  node or an ancestor that does not hold the target, or one shown dialog inside a viewport-spanning hit node, or
  (b) the one shown dialog the page itself declared modal (AX `modal`: aria-modal / `showModal()`). `Tab.name_cover`
  calls it only on the error path. On any doubt or any CDP error the message stays main's `covered by <tag>` byte for
  byte. The error now reads `not clickable (covered by dialog "2027 Links Card" (close: e65))`.
- Close control: the first rendered button/link whose **whole** name is a dismiss action (`Close`, `Dismiss dialog`,
  `×`, `No thanks`, ...). "Close account" or "Dismiss and delete" is never offered (fix wave `rf1-coder`, rH-verifier V1).
  abx never clicks it itself.
- `abx/abx/cli.py`: `Tab.key` set for frame tabs, so refs in iframes read `f<key>e<id>` as in `snapshot`.
- No new CDP method, no new tell: every method sent is already allowlisted (`rH-verifier/allowlist.txt`,
  `rf1-verifier/allowlist.txt`).
- Tests (additions only since the tests commit 34151b0, red first in `rH-coder/red.txt`): `abx/tests/test_cover.py`
  covers each expressible row of the design's negative-case matrix; `test_hover.py` FakeCDP +2 lines. Integration:
  checks for the cover in `stealth-check/t_abx.py` on new local pages `www/modal.html`, `www/ariamodal.html`,
  `www/cover-penone.html`.
- Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`, `DECISIONS.md`, `skills/browser/sites/baylandsgolflinks.com.md`.

## Proof of the Done-when
| check | result | evidence file |
|---|---|---|
| `abx click <link under modal>` exits 1 with `covered by dialog "2027 Links Card" (close: e65)`; the link gets 0 mousedowns | pass | `rf1-verifier/integration.txt` line 74 |
| `abx click e65` exits 0 and the dialog is gone from the snapshot | pass | `rf1-verifier/integration.txt` line 75 |
| the original link click then exits 0 and the probe logs the click | pass | `rf1-verifier/integration.txt` line 76 |
| same for an aria-modal dialog beside a backdrop (`Spring sale`) | pass | `rf1-verifier/integration.txt` lines 77-79 |
| the existing honeypot `covered by div` checks still pass | pass | `rf1-verifier/integration.txt` lines 23, 25 |
| unit suite: 473 passed (re-run in this wave on the same code) | pass | `rvf1-coder/unit.txt` (also `rf1-verifier/unit.txt`, `r1-review/unit.txt`) |
| tests only added to since the tests commit 34151b0; allowlist test unchanged | pass | `rvf1-coder/test-diff.txt` |
| main (c0a39d4) vs branch over 40 local pages: no page where main is better | pass | `rf1-verifier/matrix-compare.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked: `rf1-verifier/screen-state.txt` (`com.apple.loginwindow`) |
| full unit suite on the rebased branch (merge-base = origin/main c0a39d4), macOS: 473 passed | pass | `rebased-tests.txt` |

## Deferred to #151 (Follow-up to #2)
The loop cap was reached, so under the merge rule these went into one follow-up issue instead of another fix wave:
- **RV2-1 (should-fix):** the fallback to main's message on a CDP error is a stated safety contract, but it has no
  test. A mutant that removes it passes every cover test (`r2-review/mutant-cdperror-fallback.txt`).
- **V2 (should-fix, residual accepted in the design):** a full-viewport veil that *contains* one shown non-modal chat
  dialog names `dialog "Chat with us"`. Closing the chat leaves the veil, and the retry says main's `covered by div`.
  This was left as is on purpose: in the AX tree and in geometry the page looks the same as the issue's own proof page
  (`rf1-verifier/matrix-compare.txt`, veil-wraps-chat row).
- **V5, V3, V4 (nits):** decorated dismiss names ("Close (Esc)") get no close ref; quotes in names are not escaped;
  an iframe target under a top-page modal still gets `covered (by something outside its frame)`, the same as on main.
- **RV2-2, RV2, RV3, RV4 (nits):** the SKILL.md wording "bare `(covered by div)`", the ref format written in three
  places, the name of `modal_ids` that now also returns non-modal dialogs, and `shown` measured for all named dialogs.

## Unproven / not-exercised
- The 3 integration focus checks (launch restore, no focus steal, new-tab restore) did not run: the screen was locked
  on every loop-3 integration run (`rf1-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff does not touch
  launch or focus code. `chrome.py` is unchanged, and the only change in `cli.py` adds `key=` where frame Tabs are built.
- No real-site acceptance run. The change is proven on local pages only (3 in `stealth-check/www/` and 40 in the
  main-vs-branch matrix).

## Decisions made without the user (all in `DECISIONS.md`, "Covered-click errors name the cover" and "#2 gatekeeper")
- The branch was reset onto main c0a39d4 and reimplemented on main's modal and frame helpers (design section 0). The
  design reverses three loop-2 expectations, in which a backdrop *beside* a non-modal dialog names that dialog. Those
  pages stay at main's message, because they cannot be told apart from the loop-2 F2 shape (loading veil plus chat
  widget).
- Residual risks accepted at design review (S3): R5 can name a shown aria-modal dialog over an unrelated veil, and R3
  can name a non-modal dialog inside a veil (V2).
- A close control's whole name must be a dismiss action (rf1-coder). This departs from the design's "regex kept",
  because of V1 ("Close account" was offered as a close ref).
- Merged at the loop cap with should-fix RV2-1 and V2 open and deferred to #151, as the merge rule allows. The
  orchestrator also proposed a separate issue for V4. It was not filed separately because #151 already includes it.

## Loop 2 (abandoned, superseded)
The loop-2 attempt (folders `r1-*`, `r2-*`, `r3-*`, code head f47186e) was abandoned at the loop cap on blocking
finding F1: an unrelated dialog was named where main said `covered by div`. See `POSTMORTEM.md` and `gates.txt`.
Loop 3 restarted from a design note with a negative-case matrix (`design.md`) that covers F1-F3. The rows `penone`,
`loading` and `scrollbar` are in `rf1-verifier/matrix-compare.txt`.


## Loop-3 gates and checks (generated by `scripts/report.py` over the 10 loop-3 folders; all gates in `gates.txt`)

### l3-design-review — design-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-2-design-review", "round": 1, "role": "design-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 3, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| negative-case matrix covers every verifier finding so far (V1-V7, F1-F3, native, PR41 misnamings) | pass | `l3-design-review/checks.txt` |
| main measured on all 25 matrix pages; design column never worse than main | pass | `l3-design-review/../l3-designer/matrix-main.txt` |
| design fits module boundaries: page.py + Tab.key in cli.py, no new CDP method | pass | `l3-design-review/checks.txt` |

Findings:
- **S1** (should-fix) Tab.box returns page-viewport coords while spans is defined against the frame's documentElement.clientWidth/Height; mixing them breaks frame-modal. Compute spans in-frame via getBoundingClientRect on H. — checks.txt
- **S2** (should-fix) The caller is told to compute `shown` only for R3/R5 candidates, which the pure function selects; compute it for all rendered named dialogs or expose a pure candidate helper. — ../design.md
- **S3** (should-fix) R3 would name a non-modal dialog contained in a viewport-spanning non-backdrop veil; not a failure seen so far; add a negative page and record as residual risk. — ../design-pages/loading.html

### l3-designer — designer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-2-design", "round": 1, "role": "designer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| spike: Chrome 158 AX `modal` property is true for aria-modal and showModal(), false for plain role=dialog; aria-modal does not prune the page (hit node and link keep AX nodes) | pass | `l3-designer/ax-spike.txt` |
| main c0a39d4 measured on all 25 matrix pages (headless throwaway Chrome, port 9341): 'covered by div' everywhere except cookie ('covered by p'); native not clickable by ref (BLOCKED_JS path, #42) | pass | `l3-designer/matrix-main.txt` |
| PR 41 head measured on the same pages: misnames penone, loading, ariamodal-penone, ariamodal-two, header-popover (new negative case for its inside-the-hit rule) | pass | `l3-designer/matrix-pr41.txt` |

Findings:
- **D1** (should-fix) PR 41 was built on 8491e01; main has moved 29 commits (BLOCKED_JS #42, modal_ids/on_screen #3, frame refs #9). Rebasing it as is would conflict and duplicate main's modal/on-screen helpers; the design resets the branch onto origin/main and reimplements against them. — matrix-main.txt (main header) ; git log 8491e01..origin/main

### rH-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-2-code (burn-down loop 3, fresh coder on the approved design)", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red before code: tests commit 34151b0 alone; 54 failures, all in test_cover.py, all missing interface (describe_cover, Tab(key=), on_screen(seen=)) | pass | `rH-coder/red.txt` |
| unit suite green on the branch (463 passed; allowlist test unchanged and green: no new CDP method) | pass | `rH-coder/unit.txt` |
| tests-untouched diff since tests commit 34151b0: 0 removed/changed lines; 2 added lines in test_hover.py FakeCDP (answers getFullAXTree), recorded in DECISIONS.md | pass | `rH-coder/test-diff.txt` |
| integration t_abx.py: 98 PASS, 0 FAIL; cover checks 92-98 pass (modal names dialog + close ref, close works, retry clicks; aria-modal same; cover-penone keeps 'covered by div') | pass | `rH-coder/integration.txt` |
| issue proof (Done-when): modal page error names 'dialog "2027 Links Card" (close: eN)', that ref closes it, original click lands | pass | `rH-coder/integration.txt` |
| main-vs-branch regression matrix over the 25 design pages (+1 residual-risk page): every row matches the design column; only modal, cookie, ariamodal, ariamodal-scrollbar, frame-modal differ from main | pass | `rH-coder/matrix-compare.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt marks the 3 checks NOT-EXERCISED |

Findings:
- **C1** (should-fix) Design-accepted residual risk, now reproduced: a full-viewport veil that CONTAINS one shown non-modal dialog (pages/veil-wraps-chat.html) is named as the cover ('dialog "Chat with us" (close: e298)'); following that close ref leaves the veil and the retry still fails 'covered by div'. Main says 'covered by div'. Structurally identical to the issue's own proof page (backdrop wrapping a plain role=dialog), so the design cannot separate them. Recorded in DECISIONS.md; the verifier/orchestrator should rule whether Severity (a) applies to a synthetic page not seen on a real site. — matrix-compare.txt (veil-wraps-chat row), matrix-branch.txt (=== veil-wraps-chat)

### rH-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-2-verify (burn-down loop 3, verifier on the fresh coder's work)", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 1, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch 67e8f7c: 463 passed | pass | `rH-verifier/unit.txt` |
| integration t_abx.py, re-run alone: 98 PASS, 0 FAIL, 3 focus checks not exercised. (First run, concurrent with the headless matrix: 97 PASS + 1 FAIL on the #34 wait-popup check, a known main flake tracked in #149 and seen on #11's c2-verifier run; untouched by this diff) | pass | `rH-verifier/integration-2.txt` |
| tests-untouched diff since tests commit 34151b0: 0 removed/changed lines (test_hover.py +2 added lines only); vs main c0a39d4 also additions only, so no DECISIONS.md ruling needed; allowlist file unchanged, every CDP method used is already on it | pass | `rH-verifier/test-diff.txt` |
| allowlist unchanged vs main; every CDP method the diff sends is already allowlisted (no new tell) | pass | `rH-verifier/allowlist.txt` |
| issue proof (Done-when): local modal page error names 'dialog "2027 Links Card" (close: e65)', that ref closes it, the link is then clicked (checks 92-94); aria-modal 95-97; penone negative 98 | pass | `rH-verifier/integration-2.txt` |
| main-vs-branch regression over the 26 design/coder matrix pages: every row matches the design column; only modal, cookie, ariamodal, ariamodal-scrollbar, frame-modal (+ accepted residual veil-wraps-chat) differ from main | pass | `rH-verifier/matrix-compare.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen-state-2.txt |

Findings:
- **V1** (blocking) Severity (a): `\b(close|dismiss)\b` matches any button whose name merely contains the word, e.g. "Close account", "Close without saving", "Dismiss and delete". On a backdrop-wrapped dialog whose first such button is "Close account" (real dismiss: "Cancel"), the branch says `covered by dialog "Account settings" (close: e119)`; e119 is button "Close account". Following that ref fired the destructive handler (page log: ACCOUNT-CLOSED) and the retry is still covered. Main says `covered by div` and points at nothing. This is the design's own definition of worse (a close ref that would discard the agent's work). test_not_close_names has no such case. — matrix-compare.txt (close-account row), matrix-branch.txt (=== close-account, 'log: ACCOUNT-CLOSED'), matrix-main.txt (=== close-account), pages/close-account.html
- **V2** (should-fix) Reproduced the design-accepted residual risk: a full-viewport veil that contains one shown non-modal chat dialog is named `dialog "Chat with us" (close: e422)`; closing it leaves the veil and the retry says `covered by div`. Main says `covered by div`. Structurally the same as the issue's proof page, accepted at design review S3 and recorded in DECISIONS.md; the same failure mode (F2) was ruled nit in r3. Cost is one harmless extra click. Kept as should-fix for the follow-up list, not blocking, because the approved design explicitly accepts it. — matrix-compare.txt (veil-wraps-chat row), matrix-branch.txt (=== veil-wraps-chat)

### rf1-coder — coder round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-2-code fix wave after rH-verifier round 1 (burn-down loop 3, fresh coder)", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red before the fix: the new V1 tests (additions only) fail on 50a0f1a's code, 6 failures, all destructive names offered as the close ref | pass | `rf1-coder/red.txt` |
| unit suite green after the fix: 473 passed | pass | `rf1-coder/unit.txt` |
| tests-untouched diff since tests commit 34151b0: 0 removed/changed lines (fix wave adds 21 lines to test_cover.py); no DECISIONS.md ruling needed | pass | `rf1-coder/test-diff.txt` |
| integration t_abx.py: 98 PASS, 0 FAIL, 3 not exercised; cover checks 92-98 (issue proof on www/modal.html, aria-modal, cover-penone negative) pass | pass | `rf1-coder/integration.txt` |
| issue proof (Done-when): modal page names 'dialog "2027 Links Card" (close: eN)', the close ref closes it, the link is then clicked | pass | `rf1-coder/integration.txt` |
| main (c0a39d4) vs branch matrix over the same 34 pages as rH-verifier, headless throwaway Chrome on 9349: identical to rH-verifier's branch column except close-account, which now names the dialog with NO close ref (main: covered by div); 13 rows differ from main, as before | pass | `rf1-coder/matrix-compare.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt marks the 3 checks not exercised |

Findings:
- **V2** (should-fix) Not changed, deliberately: veil-wraps-chat is, in every signal the design uses (AX tree, roles, modal flag, viewport span, shown), the same as the issue's own proof page stealth-check/www/modal.html (viewport-spanning node wrapping one shown, named, non-modal dialog with a Close button). Any rule that drops veil-wraps-chat drops the Done-when; only a geometry heuristic (dialog position) could split them, which design section 1 rejects. Cost when wrong: one harmless close click, then main's 'covered by div'. Recorded in DECISIONS.md; for the follow-up issue. — matrix-compare.txt (veil-wraps-chat and modal rows); ../rH-coder/pages/veil-wraps-chat.html vs stealth-check/www/modal.html

### rf1-verifier — verifier round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-2-verify (burn-down loop 3, round 2: narrowed re-verify of fix wave rf1 / bd25251)", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD bd25251: 473 passed | pass | `rf1-verifier/unit.txt` |
| integration t_abx.py on bd25251: 98 PASS, 0 FAIL, 3 not exercised (focus checks, screen locked); cover checks (issue #2) all PASS | pass | `rf1-verifier/integration.txt` |
| tests-untouched diff since tests commit 34151b0 (and vs main c0a39d4): 0 removed/changed test lines, additions only; no DECISIONS.md ruling needed | pass | `rf1-verifier/test-diff.txt` |
| issue proof (Done-when): www/modal.html error names 'dialog "2027 Links Card" (close: e65)', that ref closes it, the link is then clicked (integration cover checks); also matrix rows modal/ariamodal/frame-modal | pass | `rf1-verifier/integration.txt` |
| main (c0a39d4) vs branch (bd25251) regression run, same driver as rH-verifier/rf1-coder, headless throwaway Chrome on 9361, 40 local pages (34 prior + 6 new for the fix-wave diff): every one of the 34 prior rows gives the same branch result as rf1-coder; on no page is main better than the branch; no destructive handler fired on either side (grep ACCOUNT-CLOSED|DRAFTS-DELETED|WORK-DISCARDED = 0) | pass | `rf1-verifier/matrix-compare.txt` |
| allowlist unchanged vs main; fix-wave diff sends no CDP method | pass | `rf1-verifier/allowlist.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt marks the 3 checks not exercised |

Findings:
- **V2** (should-fix) Still open, unchanged by design: veil-wraps-chat names dialog "Chat with us" (close ref), closing it leaves the veil, retry says covered by div (main: covered by div). The coder's DECISIONS.md reasoning holds (same AX/geometry shape as the Done-when page www/modal.html); cost is one harmless extra click. For the follow-up issue at the cap, not a regression of the fix wave. — matrix-compare.txt (veil-wraps-chat row), matrix-branch.txt (=== veil-wraps-chat)

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-2-review (burn-down loop 3, round 1: code review of PR 41 at 99fc427, code head bd25251)", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 99fc427 (code = bd25251): 473 passed | pass | `r1-review/unit.txt` |
| tests-untouched diff since tests commit 34151b0: 0 removed/changed lines (test_cover.py +21, test_hover.py +2, additions only, recorded in DECISIONS.md); test_allowlist.py unchanged vs main; branch 0 commits behind origin/main | pass | `r1-review/test-diff.txt` |
| issue proof (Done-when), spot-checked in the verifier's raw run at bd25251: modal.html error 'covered by dialog "2027 Links Card" (close: e65)', that ref closes it, the link is then clicked; aria-modal page same; cover-penone keeps 'covered by div' (lines 74-80) | pass | `r1-review/../rf1-verifier/integration.txt` |
| main (c0a39d4) vs branch regression over 40 local pages, read row by row: no row where main is better; all branch-only names hold the hit point or are the one shown aria-modal dialog | pass | `r1-review/../rf1-verifier/matrix-compare.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked in the verifier's run: ../rf1-verifier/screen-state.txt (com.apple.loginwindow); reviewer ran no integration (lane A only) |

Findings:
- **RV1** (should-fix) REPORT.md and the PR body are the abandoned loop-2 report: 'Outcome: abandoned', code head f47186e, the old describe_cover(nodes, hit) signature, F1 listed as a failing blocking row. None of it describes the loop-3 code (R0-R6, describe_cover(nodes, hit, target, *, spans, shown), name_cover, SEEN_JS/SPANS_JS) or its proof. Merge rule (4) needs a REPORT.md whose table proves the Done-when; shipped as is, the PR tells the user the change was abandoned. — REPORT.md lines 3 and 8-9 ('Outcome: abandoned', 'code head f47186e', 'describe_cover(nodes, hit)'); gh pr view 41 body begins with the same text

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-2-code (burn-down loop 3, review fix wave 1 after r1-review: RV1 stale REPORT.md / PR body)", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch (code unchanged since bd25251; this wave touches only evidence/REPORT.md): 473 passed | pass | `rvf1-coder/unit.txt` |
| tests-untouched diff since tests commit 34151b0: 0 removed/changed lines (test_cover.py +21, test_hover.py +2); test_allowlist.py unchanged vs origin/main; branch 0 commits behind origin/main | pass | `rvf1-coder/test-diff.txt` |
| integration t_abx.py | not-exercised | no code or browser-behaviour change in this wave (REPORT.md and PR body only); last run on the same code bd25251: ../rf1-verifier/integration.txt (98 PASS, 0 FAIL, 3 focus checks not exercised, screen locked) |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-2-verify (burn-down loop 3, re-check after review fix wave 1: RV1 stale REPORT.md / PR body)", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py re-run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV1 fixed, REPORT.md: tables regenerated by report.py over the 8 loop-3 folders match REPORT.md line for line (91/91 lines, 0 missing); no loop-2 verdict section in the tables; 'abandoned' / f47186e appear only in the short 'Loop 2 (abandoned, superseded)' pointer and in RV1's own quoted claim; prose names describe_cover(nodes, hit, target, *, spans, shown) which matches page.py:172, Tab.name_cover (page.py:587), Tab key= in cli.py and the three www pages, all present | pass | `rvf1-verifier/report-regen-check.txt` |
| RV1 fixed, REPORT claims grounded in the code: describe_cover signature, name_cover, SEEN_JS/SPANS_JS, cli.py key=key, www/modal.html, ariamodal.html, cover-penone.html | pass | `rvf1-verifier/report-claims.txt` |
| RV1 fixed, PR 41: body = 'Closes #2' + REPORT.md verbatim + evidence pointer and attribution trailer; isDraft=false, state OPEN, mergeable MERGEABLE, headRefOid 6e32112 = branch HEAD | pass | `rvf1-verifier/pr-body-vs-report.txt` |
| issue proof (Done-when) rows cited in REPORT.md exist at the cited lines of rf1-verifier/integration.txt (74-79: dialog "2027 Links Card" (close: e65), close works, retry clicks; Spring sale same; 23, 25 honeypot covered by div) | pass | `rvf1-verifier/../rf1-verifier/integration.txt` |
| fix wave changed no code: git diff bd25251..HEAD outside evidence/ is empty; branch 0 commits behind origin/main | pass | `rvf1-verifier/code-unchanged.txt` |
| regression: full unit suite on HEAD 6e32112: 473 passed | pass | `rvf1-verifier/unit.txt` |
| tests-untouched diff since tests commit 34151b0: 0 removed/changed lines (test_cover.py +21, test_hover.py +2); test_allowlist.py unchanged vs origin/main | pass | `rvf1-verifier/test-diff.txt` |
| integration t_abx.py re-run | not-exercised | browser behaviour unchanged: the fix wave touched only evidence/ (code-unchanged.txt); last integration run on the identical code bd25251 is ../rf1-verifier/integration.txt (98 PASS, 0 FAIL, 3 focus checks not exercised, screen locked) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-2-review (burn-down loop 3, round 2: code review of PR 41 final diff at 6d07e6f, code head bd25251)", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on PR head 6d07e6f (code = bd25251): 473 passed | pass | `r2-review/unit.txt` |
| tests-untouched diff since tests commit 34151b0: 0 removed/changed lines (test_cover.py +21, test_hover.py +2); test_allowlist.py unchanged vs main; no CDP method string added in abx/abx; branch merge-base = origin/main c0a39d4 | pass | `r2-review/test-diff.txt` |
| issue proof (Done-when), read in the last verifier's raw run on the same code bd25251: modal.html error 'covered by dialog "2027 Links Card" (close: e65)', the ref closes it, the link is then clicked; aria-modal row and penone R0 row also pass; 98 PASS / 0 FAIL | pass | `r2-review/../rf1-verifier/integration.txt` |
| main (c0a39d4) vs branch regression over 40 local pages, read row by row: no row where main is better (branch-only names all hold the hit point or are the one shown declared modal; veil-wraps-chat is the design-accepted residual V2) | pass | `r2-review/../rf1-verifier/matrix-compare.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked in the last integration run: ../rf1-verifier/screen-state.txt (com.apple.loginwindow); this reviewer ran no integration (lane A only; code unchanged since that run) |

Findings:
- **RV2-1** (should-fix) The design's safety contract 'on any CDP error the message stays main's covered by <tag>' (design.md section 1, DESIGN-abx.md, REPORT.md) has no test. Mutating the fallback to 'except ZeroDivisionError' leaves every test that reaches Tab.cover green (118 passed in test_cover/test_hover/test_page/test_select/test_click_guard). The fallback matters: without it, a cover node that detaches between the hit test and name_cover raises 'DOM.resolveNode: node is detached', which cli.on_ref (cli.py, re.search resolveNode) turns into 'stale ref, run snapshot', blaming the agent's valid ref instead of reporting the cover. A later refactor could drop it silently. — r2-review/mutant-cdperror-fallback.txt (mutant at page.py:595, cover tests 118 passed, exit 0; the full-suite failures there are path-only tests run from a copy outside the repo, listed in the file)
