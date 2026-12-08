# #276 A block page served with 429/503 gets its backoff hold and its logged status

Status: gatekeeper round 1 passed. Coder, verifier and reviewer round 1 all pass with nits only; merged under the
merge rule (not at the loop cap).

## What changed
- `abx/abx/cli.py` `Run.act`: `check_status(doc)` now runs before `check_challenge()` (two lines swapped, docstring
  order updated). `check_challenge` raises `Fail("challenge", 3)`, so before this a block page's HTTP status was never
  read. `check_status` raises no `Fail` of its own (on a hung page `Tab.read` times out, as `check_challenge`'s own
  read did first on main, same exit 3), and the challenge line is inserted at index 0, so the hand-off still comes
  first.
- A block page served with 429/503 (title `Just a moment...`, `Access denied | … Cloudflare …`) now gives exit 3 and
  the `challenge:` line as before, plus `backoff: HTTP 429 from <site>; the next act there waits 12xs`, a hold of
  2 min or more in `pacing.json` with `backoff {<site>: 1}`, and `status: 429` on the log row. Before: no backoff
  line, the next slot 1 to 8 s away, `status: null`.
- A block page with another status logs it (`status: 403`, `HTTP 403` line), so the log tells a 403 block from a 429.
- `DESIGN-abx.md` (429/503 bullet) and `skills/browser/SKILL.md` (backoff paragraph) say a block page's status counts.
  `DECISIONS.md` (#276 entry) records the side effects and the deferrals.
- Tests first (afd9036e, added lines only): three `cli.main` tests on a fake Chrome in
  `abx/tests/test_challenge_count.py`, and `stealth-check/t_abx.py` check 178 on a [::1] server answering 429 with a
  block title. No new CDP method, no new tell (`r1-verifier/tells.txt`).

## Proof it works (the issue's Done-when)
- Unit: `abx open` onto a 429 or 503 page titled `Just a moment...` exits 3, prints the hand-off first, then
  `backoff: HTTP <status> from shop.test`, leaves `backoff {shop.test: 1}` with the next slot at least 115 s away, and
  logs the status. A 403 block page logs 403. The 3 tests fail on main's code (`r1-coder/red.txt`,
  `r1-verifier/red-main-unit.txt`) and pass on the branch (`r1-gatekeeper/rebased-tests.txt`, 696 passed).
- Integration check 178, branch vs main, same t_abx.py: on the branch a [::1] 429 `Just a moment...` page gives
  exit 3, `backoff: HTTP 429 from ::1; the next act there waits 136s`, `backoff {'::1': 1}`, ::1 held 136 s, log
  status 429 (`r1-verifier/integration-branch.txt`, full run 178 PASS, 0 FAIL). With main's `cli.py` it fails: no
  backoff line, backoff None, held 7 s, status None (`r1-verifier/integration-main.txt`). Main's run also failed #164
  V1 and #34 (known flaky checks, #209 and #149), which pass on the branch, so main does better on nothing.
- End to end, real CLI, throwaway Chrome on 9341, local pages, same script on both trees (`r1-verifier/repro_e2e.py`,
  `e2e-branch.txt`, `e2e-main.txt`): 429 and 503 `Just a moment...`, the `Access denied | ... Cloudflare` 429 and a
  click onto the block page all hold ::1 for 122-140 s on the branch, and the next open is refused with
  `backoff after HTTP 429/503`. Main holds 3-6 s, logs status None and lets the next open out after 4.1 s.
- Test changes are added lines only (62 + 40, 0 removed); nothing to rule (`r1-gatekeeper/tests-untouched.txt`).

## Unproven or not exercised
- Focus checks (5): the screen was locked in every integration run (`r1-verifier/screen-state.txt`:
  `com.apple.loginwindow`). The diff swaps two calls in `Run.act` after the `finally` that restores focus; it touches
  no launch or focus code.
- That Cloudflare's rate-limit page (error 1015) is a 429 titled `Access denied | …` is the issue's report, not
  checked here; the fix covers any title `detect_challenge` matches.
- Whether real challenge pages are served with 503 (which now holds the site after the user clears it) is not checked.

## Decisions made without the user
- A block page with a status other than 429/503 now ends the domain's backoff streak, by DESIGN's rule "any other
  status resets n"; main left the streak alone only because it never read the status. In one sequence (429, then a
  non-429/503 block page, then 429) the second hold is 2 min instead of 4. `DECISIONS.md` #276 gives the undo.
- A 503 block page holds the site 2-2.4 min even after the user clears it, and a third 429/503 in a row (480-576 s)
  can pass the 540 s default `ABX_MAX_WAIT`, so that act is refused instead of slept (verifier nit V1-N2, recorded in
  `DECISIONS.md`). This is DESIGN's 429/503 rule as written.
- Check 178 runs under its own agent and ABX_HOME after the action-log check, as check_leave_guard does.
- The proposed follow-up below went onto #207 as a comment rather than a new issue (same root).

## Deferred
- R1-N1 (nit): SKILL.md:104 says the act "succeeded" after an `HTTP 403` line, which a 403 block page now prints under
  exit 3. Filed as #298.
- An act whose command fails after a navigation (`type` "nothing typed", `upload` "no file chooser opened", `select`
  "the page changed") also skips the status read: no hold, `status: null`. Not reproduced; from reading
  `abx/abx/cli.py`. Same root as #207 (work after `fn` is skipped when it raises); added to #207 with a Done-when
  (https://github.com/danielphang/agent-browser/issues/207#issuecomment-7514355764).
- V1-N1 and R1-N2 (wording: "check_status never raises", stale "check 178 on main not exercised") are fixed in this
  file and the PR body.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)", "main-vs-branch integration run (t_abx.py check 178 on main)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit afd9036e with main's abx/abx; the 3 new tests fail for the bug itself (429 and 503 block pages print no `backoff:` line; the 403 block page prints no `HTTP 403` line: the status is never read); 693 others pass | pass | `r1-coder/red.txt` |
| unit suite with the fix (the diff in its header is HEAD 116d2c25's abx/abx change): 696 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit): cli.main `open` onto a new document titled `Just a moment...` with status 429 and with 503 exits 3, line 1 `error: challenge`, line 2 the `challenge: block page` hand-off, prints `backoff: HTTP <status> from shop.test; the next act there waits`, pacing.json backoff == {shop.test: 1} with the next slot >= 115 s away, one log row with that status; a 403 block page logs status 403 and prints `HTTP 403` | pass | `r1-coder/unit.txt` |
| main vs branch on a fake Chrome (main: proof-fake-main.txt, branch: the evidence file), `abx open` through cli.main for 5 pages (429 `Too Many Requests` control; 429 `Just a moment...`; 429 `Access denied | ... Cloudflare ...`; 503 and 403 `Just a moment...`): main gives the block pages no backoff line, no backoff entry, next slot 1-8 s away and status null; the branch gives 429/503 block pages the backoff line under the hand-off, backoff {shop.test: 1}, next slot 122-126 s away, status logged; the control is the same on both | pass | `r1-coder/proof-fake-branch.txt` |
| integration t_abx.py (afd9036e plus the fix, identical to HEAD 116d2c25 per it-tree.txt): 178 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof (integration, check 178): a [::1] server answering 429 with title `Just a moment...`, opened with pacing on under its own agent and ABX_HOME: exit 3, `challenge:` line first, `backoff: HTTP 429 from ::1; the next act there waits 143s`, pacing.json backoff {'::1': 1}, ::1 held 143 s after exit, log statuses [429] | pass | `r1-coder/it/transcript.txt` |
| tests-untouched: git diff afd9036e -- abx/tests stealth-check/t_abx.py is empty at HEAD 116d2c25; the tests commit adds 102 lines and removes none | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch integration run (t_abx.py check 178 on main) | not-exercised | left to the verifier; the coder ran the branch only. Main's behaviour on the same pages is in red.txt and proof-fake-main.txt. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) in both integration runs"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 6c6a04c4: 696 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| issue proof (unit), red on main: the branch's test_challenge_count.py run against main's abx code (git archive of HEAD with abx/abx/cli.py from origin/main eace4515) fails the 3 new tests for the bug itself (429 and 503 block pages print no backoff line; the 403 block page prints no HTTP 403); the other 7 pass. Green on the branch in unit.txt | pass | `r1-verifier/red-main-unit.txt` |
| integration t_abx.py at HEAD 6c6a04c4: 178 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-verifier/integration-branch.txt` |
| issue proof (integration check 178, branch): [::1] 429 page titled `Just a moment...`, pacing on: exit 3, line 1 `error: challenge`, `backoff: HTTP 429 from ::1; the next act there waits 136s`, backoff {'::1': 1}, ::1 held 136 s after exit, log statuses [429] | pass | `r1-verifier/integration-branch.txt` |
| main-vs-branch regression run, integration: the same t_abx.py with main's cli.py: check 178 FAILs on main (no backoff line, backoff=None, held 7 s, log statuses [None]); it passes on the branch. Main's run also FAILed #164 V1 and #34, code the diff does not touch; both PASS on the branch, so no check is better on main | pass | `r1-verifier/integration-main.txt` |
| main-vs-branch regression run, end to end: repro_e2e.py, real abx CLI on a throwaway Chrome (port 9341) and local [::1]/127.0.0.1 servers, same script on both trees. Branch: 429 and 503 `Just a moment...`, 429 `Access denied | ... Cloudflare ...` and a click from a 127.0.0.1 page onto the [::1] 429 block page all exit 3 with the hand-off first, a backoff line, backoff {'::1': 1}, ::1 held 122-140 s, status logged; the next open on ::1 with ABX_MAX_WAIT=30 is refused (`backoff after HTTP 429/503`); a 403 block page prints `HTTP 403`, logs 403, no hold. Main: every block page logs status None, no backoff, ::1 held 3-6 s, and the next open goes out after 4.1 s. The non-block 429 control is the same on both (held 124/137 s) | pass | `r1-verifier/e2e-branch.txt` |
| tests-untouched: no merge commits after tests commit afd9036e; git log -p --first-parent --no-merges afd9036e..HEAD -- abx/tests stealth-check/t_abx.py is empty; afd9036e adds 102 test lines and removes 0, so there is nothing to rule in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) in both integration runs | not-exercised | screen locked: screen-state.txt, screen-state-it-branch.txt and screen-state-it-main.txt show com.apple.loginwindow; integration-branch.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD c7b28bd6: 696 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched at HEAD c7b28bd6: no merges after tests commit afd9036e, no test line changed after it, afd9036e removes 0 test lines; origin/main is still the merge base and merge-tree with origin/main is clean | pass | `r1-review/tests-untouched.txt` |

### r1-gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "09-gate", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) on the final code"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict: r1-coder pass, r1-verifier pass (2 nits), r1-review pass (2 nits); no blocking finding and no failed check in the last verifier (r1) or last reviewer (r1) | pass | `r1-gatekeeper/gates.txt` |
| spot check: r1-verifier check 178 PASS on the branch (held 136 s, status 429) and FAIL on main (backoff None, held 7 s, status None), e2e scenario b/c, r1-review unit.txt 696 passed; the reviewer's head c7b28bd6 differs from HEAD only in evidence/ | pass | `r1-gatekeeper/spot-check.txt` |
| unit suite after git merge origin/main (already up to date, merge base eace4515 = origin/main) at HEAD 4b298cd7, macOS: 696 passed, exit 0 | pass | `r1-gatekeeper/rebased-tests.txt` |
| tests-untouched, whole branch: added lines only vs origin/main (62+0 test_challenge_count.py, 40+0 t_abx.py); no test line changed after the tests commit afd9036e; no merge commits; nothing to rule | pass | `r1-gatekeeper/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) on the final code | not-exercised | screen locked in every integration run (r1-verifier/screen-state.txt: com.apple.loginwindow). The diff swaps two calls in Run.act after the finally that restores focus; no launch or focus code changed. |
