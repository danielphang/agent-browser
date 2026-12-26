# #235: a page still loading from a slow site is not handed off as hung

**Status (gatekeeper, burn-down loop 5).** The merge rule holds. The last verifier (`r4-verifier`) and the last
reviewer (`r1-review2`) both pass with no `blocking` or `should-fix` finding and no failed check. The reviewer read
the final diff at 7a8bdf61; since then only `DECISIONS.md` and evidence changed. `origin/main` 84774172 is merged in
(483e43fe), and `git merge origin/main` at the gate was already up to date (`g5-gatekeeper/merge.txt`). Unit suite at
the gate: 858 passed (`g5-gatekeeper/rebased-tests.txt`). Gates for every verdict: `gates.txt`. Spot check of the
last verdicts' raw files: `g5-gatekeeper/spot-check.txt`.

**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads,
`Page.enable`, the AX tree, layout, hit tests) until the new page commits. It answers browser-side calls (history,
input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`). So a held read raised `TimeoutError` after 15 s, and
`Run.main` took every `TimeoutError` for a dialog or a hung page. A dialog also stops the screenshot, which is what
tells the two apart.

**What changed.**
- `Tab.send` judges a call that timed out once, where it timed out, by one `Page.captureScreenshot` (1 s) of the
  page, and raises the verdict as the exception's type: `Loading` (Chrome sends one), `Crashed` (refused at once) or
  a plain `TimeoutError` (none: held). `Tab.crashed` is gone. Only a call on the page's own session can be `Loading`.
- `Tab.read` rides `Loading` out, so `back`, `click` and `wait` no longer exit 3 on a slow page.
- `Run.main` maps the type: `Loading` is exit 1 `error: the page is still loading (the site has not answered yet) —
  run abx snapshot in a moment`, `Crashed` keeps #289's exit 1, any other `TimeoutError` keeps exit 3.
- `wait` reads no frames, and takes no error screenshot, while the page itself can't be read.
- `open` goes on in a tab that is still loading, as in a crashed one (#289), and readies it right after
  `Page.navigate`, so an agent can leave a site that never answers. A tab a JS dialog holds still hands off.
- Fix wave 1 (R235-1): one judgment per timed-out call; a dialog-held `open` sends 1 screenshot where main sends 2.
- Fix wave 2 (tests only, ebd4eadb): R2-235-1 and R2-235-2 are each pinned by a test that is red under the reviewer's
  mutation (`r4-verifier/mutation-oopif.txt`, `r4-verifier/mutation-unready.txt`).
- SKILL.md, DESIGN-abx.md, DECISIONS.md. No new CDP method (`Page.captureScreenshot` was already allowlisted);
  `test_allowlist.py` and TELLS.md equal main's (`r4-verifier/cdp-methods.txt`).

**Proof.** Integration at the code of the head (42a7f022; later commits are evidence and DECISIONS.md only):
227 PASS, 0 FAIL, 9 not exercised (`r4-verifier/integration.txt`). Done-when: `click` to a page answering after
17 s exits 0 in 18.2 s; `back` to it after the cookie page exits 0 in 17.2 s with `settle: timeout` and
`url=/slow17`, and the server saw `/slow17` twice. `open` of a 33 s page exits 1 `still loading`, then `wait` exits 0.
`open` leaves a never-answering site. An alert during `wait` still exits 3. Main vs branch on the same harness and
ports: main 223 PASS 4 FAIL, branch 227 PASS 0 FAIL; the four are #235's checks, and main passes nothing the branch
fails (`r4-verifier/main-vs-branch.txt`). Earlier real-CLI comparison, main ec78c30a (`r1-coder/main-vs-branch.txt`):

| step | main | branch |
|---|---|---|
| `click` a link to a page answering after 17 s | exit 3, 16.4 s | exit 0, 18.2 s, url=/slow17 |
| `back` to it after a cookie made Chrome fetch it again (Done-when) | exit 3, 15.6 s | exit 0, 17.2 s, `settle: timeout`, url=/slow17 |
| `open` a page answering after 33 s | exit 3, 33.1 s | exit 1 `still loading`, 33.0 s |
| `open` another page while a site never answers | exit 3, 15.3 s | exit 0, 31.4 s, url=/start |
| control: `wait` while a page's own alert is up | exit 3, 20.2 s | exit 3, 20.9 s |

**Tests.** The branch's own commits after the tests commit b6c6578e add 149 test lines and remove or change none.
The merge 483e43fe moved #235's four integration checks from `ALL_CHECKS[216..219]` to `[226..229]` and changed one
run-order comment (main had taken 216..225). The r4 verifier ruled that accepted in DECISIONS.md. No unruled test
change is left (recomputed in `g5-gatekeeper/spot-check.txt`).

**Unproven / not exercised.**
- The 9 focus and frontmost checks of the integration run: the screen was locked (`r4-verifier/screen-state.txt`,
  `com.apple.loginwindow`). The diff changes `Run.act`'s handling of a loading tab before `open` navigates, which
  sits in the same function as the `frontmost`/`restore_front` bracket, and readies the tab (focus emulation, TELLS
  A12). This PR needs one unlocked `t_abx.py` run on main. The R2-235-2 unit test pins the call order, not the window.
- #331's exit 3 on a slow attachment is likely gone (inferred, not run).

**Deferred.** #378 (V235-1 stale refs after a snapshot rides out a held read; C2-235-2 `t_abx.py` port guard misses
`WEB_PORT+7`/`+8`; RV2-235-2 1 s judgment screenshot, not reproduced). Earlier: #334 (`back` started while a page is
still loading), #335 (a held call costs its full 15 s), #336 (on main too: `_blank` click to a slow site reports
`about:blank`). Check 113's key-window race is #209.

**Decisions made without you** (DECISIONS.md, #235 entry): only a call on the page's session can be `Loading`; a
call still held at its timeout is exit 1, not `url=?` and exit 0; `open` leaves a loading tab; `wait` skips frames and
the error screenshot while the page can't be read; one judgment per timed-out call; the loop-5 merge renumbers #235's
integration checks (ruled accepted); three nits deferred to #378 rather than a fix wave.

## Verdicts

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (5)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at a9b7c62f: 772 passed | pass | `r1-coder/pytest.txt` |
| tests red before the fix: tests commit b6c6578e on main's code, 5 of the 6 new unit tests fail with exit 3 `page not responding` (back, click, wait found, wait timeout, snapshot while loading); the dialog guard passes, as on main | pass | `r1-coder/red.txt` |
| wait timing test red before its fix: 23c6eab0 on 603b1331, `wait --timeout 0` on a held page took 5.9 s against a 2.5 s bound | pass | `r1-coder/red-wait.txt` |
| open-while-loading test red before its fix: 8a0ecce0 on 3a1281e3, `open` of another URL exits 1 `the page is still loading` | pass | `r1-coder/red-open.txt` |
| issue proof (unit) at a9b7c62f: the 8 tests in test_slow_page.py and the 6 in test_hung_page.py (#185's hand-off test among them) pass | pass | `r1-coder/green.txt` |
| integration run at a9b7c62f: 219 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof Done-when (integration checks 216, 217): `click` to a page answering after 17 s exits 0 in 18.1 s with url=/slow17; `click` the cookie-setting next page, then `back` exits 0 in 17.2 s with `settle: timeout` and url=/slow17, and the server saw /slow17 twice | pass | `r1-coder/integration.txt` |
| comment widening (integration checks 218, 219): `open` of a page answering after 33 s exits 1 `the page is still loading` at 30.3 s and `wait --text` then exits 0; `open` of another page leaves a never-answering one, exit 0 with its url= | pass | `r1-coder/integration.txt` |
| a JS dialog still hands off: integration check 213 (an alert the page opens while `wait` reads: wait and the next open exit 3) | pass | `r1-coder/integration.txt` |
| focus and frontmost checks of the integration run (5) | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt); t_abx records them as NOT-EXERCISED |
| tests untouched after the tests commit: b6c6578e..a9b7c62f adds 36 + 44 test lines and removes none; only the three tests commits touch abx/tests or t_abx.py | pass | `r1-coder/tests-diff.txt` |
| main-vs-branch regression run through the real CLI (main ec78c30a): main exits 3 on every slow-page step; the branch exits 0 for click and back, 1 `still loading` for open past 30 s, wait gets the page, open leaves a never-answering site; the dialog control exits 3 on both | pass | `r1-coder/main-vs-branch.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (5)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 9453e6b2: 772 passed | pass | `r1-verifier/pytest.txt` |
| integration run at 9453e6b2: 219 PASS, 0 FAIL, exit 0; #235 checks 216-219 and dialog check 213 pass | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks of the integration run (5) | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt); t_abx records them NOT-EXERCISED |
| tests untouched after the tests commit b6c6578e: 0 removed or changed test lines, added lines only (36 + 44), no merge commits | pass | `r1-verifier/tests-diff.txt` |
| issue Done-when, real CLI on local pages: open /start, click to /slow17 (17 s) exit 0 url=/slow17, click /next (cookie), back exit 0 in 17.2 s with settle: timeout and url=/slow17; server saw /slow17 twice | pass | `r1-verifier/vrepro-branch.jsonl` |
| issue Done-when, dialog still hands off: an alert the page opens with no act running gives exit 3 for wait and snapshot; #185's test_hung_page.py passes with test_slow_page.py (14 passed) | pass | `r1-verifier/issue-proof-unit.txt` |
| issue proof unit tests red on main: branch's test_slow_page.py on main's code, 7 of 8 fail (the dialog guard passes, as intended) | pass | `r1-verifier/issue-proof-unit-main.txt` |
| main-vs-branch regression run, same script and pages (Done-when flow, page-initiated slow navigation at 1 s and 6 s, target=_blank to a slow page, open past 30 s + wait, alert, 90 s busy loop with and without a compositor animation): no step where main exits 0 and the branch does not; dialog and busy-loop controls exit 3 on both | pass | `r1-verifier/main-vs-branch.txt` |
| no new CDP method or tell: the only CDP method in the production diff is Page.captureScreenshot, already allowlisted; test_allowlist.py and TELLS.md unchanged | pass | `r1-verifier/stealth-check.txt` |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["integration run at this head"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at PR head 205e9777: 772 passed | pass | `r1-review/pytest.txt` |
| tests untouched: git log -p --first-parent --no-merges b6c6578e~1..HEAD -- abx/tests stealth-check/t_abx.py has no removed test line; no merge commits on the branch | pass | `r1-review/../r1-verifier/tests-diff.txt` |
| issue Done-when (back to a 17 s page exits 0 with url=/slow17 and settle: timeout; t_abx check passes; dialog still exit 3; #185's test passes), read from the verifier's raw files | pass | `r1-review/../r1-verifier/integration.txt` |
| integration run at this head | not-exercised | reviewer role runs no integration (one lane at a time); the verifier's run at 9453e6b2 (219 PASS, 0 FAIL) covers the same code: 205e9777 adds evidence only |

Findings:
- **R235-1** (should-fix) One timed-out call on the page's session is judged up to three times: Tab.send probes and decides, then act probes again for `open`, then Run.main probes again. A reader asking 'where does the loading/held/crashed verdict come from' must trace three sites that re-ask the same question, and each re-ask costs a 1 s screenshot on the exit-3 path. On `open` of a dialog-held page the branch sends 3 probes where main sent 2, so DECISIONS.md:3048 ('now sent twice') undercounts. — probe-count.txt: `open` with a dialog-held page, exit 3, screenshot probes=3; `snapshot` dialog-held, probes=2 (one held call). Driven by probe_count.py on the PR's own fake Chrome (abx/tests/test_slow_page.py).

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (5)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| fix-wave tests red before the fix: 6f03fdfb on af22959a code, a dialog-held `open` sends 3 screenshots and a crashed tab's `snapshot` 2, against 1 expected; the other 14 tests in test_hung_page.py and test_slow_page.py pass | pass | `rvf1-coder/red.txt` |
| unit suite on the fix (6f03fdfb plus the uncommitted page.py/cli.py change that is b9757c43): 774 passed | pass | `rvf1-coder/pytest.txt` |
| main vs r1 vs fix on the PR's two fake Chromes, screenshot probes per command: dialog-held `open` 2 / 3 / 1, dialog-held `snapshot` 1 / 2 / 1, crashed `snapshot` 1 / 2 / 1, crashed `open` 1 / 2 / 1, still-loading `snapshot` 1 / 2 / 2 (two held calls; main exits 3 there); exit codes and first lines identical between r1 and fix | pass | `rvf1-coder/probe-count.txt` |
| integration run at b9757c43: 219 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `rvf1-coder/integration.txt` |
| issue proof Done-when at b9757c43 (checks 216, 217): `click` to a 17 s page exits 0 in 18.1 s; `back` to it after the cookie page exits 0 in 17.2 s with the slow page's url and the server sees it twice; widening (218, 219): `open` of a 33 s page exits 1 `still loading` at 30.3 s then `wait --text` exits 0; `open` leaves a never-answering page, exit 0 in 31.3 s | pass | `rvf1-coder/integration.txt` |
| a JS dialog still hands off at b9757c43: integration check 213 (an alert the page opens during `wait`: wait and the next open exit 3, the tab does not navigate); #185's test_hung_page_hands_off_with_exit_3 passes | pass | `rvf1-coder/integration.txt` |
| focus and frontmost checks of the integration run (5) | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt); t_abx records them as NOT-EXERCISED |
| tests untouched: git log -p --first-parent --no-merges b6c6578e~1..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines; this wave adds 15 lines to abx/tests/test_hung_page.py; no merge commits on the branch | pass | `rvf1-coder/tests-diff.txt` |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (5)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R235-1 fixed, reviewer's own script unchanged (r1-review/probe_count.py) on main ec78c30a vs head 3fb6848a: dialog-held `open` screenshots 2 (main) -> 1 (head), was 3 at r1; dialog-held `snapshot` 1 -> 1; still-loading `snapshot` 1 -> 2 (main exits 3 there, head exits 1 `still loading`). Coder's extended script: crashed `snapshot` 1 -> 1, crashed `open` 1 -> 1, dialog-held `open` (hung fake) 2 -> 1. Exit codes and first lines match main except the still-loading case the issue changes | pass | `rvf1-verifier/probe-count.txt` |
| R235-1 one judgment per timed-out call: Tab.send against a stub CDP raises Loading / Crashed / TimeoutError on the page's session and TimeoutError / Crashed / TimeoutError on an out-of-process frame's session (screenshot sent / refused / none), one screenshot on the page's session each; whole commands on the slow fake send exactly as many judgment screenshots as calls that timed out (1/1, 1/1, 2/2: the still-loading `snapshot`'s 2 are createIsolatedWorld and getFullAXTree, not one call judged twice) | pass | `rvf1-verifier/probe-per-call.txt` |
| unit suite at 3fb6848a: 774 passed | pass | `rvf1-verifier/pytest.txt` |
| integration run at 3fb6848a: 219 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `rvf1-verifier/integration.txt` |
| issue proof (Done-when and widening) at 3fb6848a: `click` to a 17 s page exits 0 (18.0 s); `back` to it exits 0 and the server sees it twice; `open` of a 33 s page exits 1 `still loading` (30.3 s) then `wait --text` exits 0; `open` leaves a never-answering page, exit 0 (31.3 s); a crashed tab's `snapshot` exits 1 `the tab crashed` and an alert during `wait` still hands off with exit 3 (integration.txt lines 179, 181, 184-187) | pass | `rvf1-verifier/integration.txt` |
| focus and frontmost checks of the integration run (5) | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt); t_abx records them as NOT-EXERCISED |
| tests untouched: git log -p --first-parent --no-merges b6c6578e~1..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (blank lines included), 288 added; this wave adds 15 lines to abx/tests/test_hung_page.py; no merge commits on the branch; origin/main is still ec78c30a, the merge base | pass | `rvf1-verifier/tests-diff.txt` |

### r2-review — correctness-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (5)"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 3cd7f6f9 (up to date with origin/main ec78c30a, no merge needed): 774 passed | pass | `r2-review/pytest.txt` |
| tests untouched: b6c6578e~1..HEAD adds 344 test lines and removes or changes none; no merge commits; merge base is origin/main | pass | `r2-review/tests-diff.txt` |
| issue proof (Done-when) and widening at the code of HEAD: rvf1-verifier's integration run at 3fb6848a, whose code equals HEAD (empty diff), has checks 216-219 PASS (click to a 17 s page exit 0; back to it exit 0 with url=/slow17 and two server GETs; open past 30 s exit 1 still loading then wait exit 0; open leaves a never-answering site) and the alert hand-off check PASS, 219 PASS 0 FAIL | pass | `r2-review/head-equivalence.txt` |
| no CDP method off the allowlist: the only method name the diff adds in abx/abx is Page.captureScreenshot, already on main's allowlist; test_allowlist.py and TELLS.md unchanged | pass | `r2-review/head-equivalence.txt` |
| focus and frontmost checks of the integration run (5) | not-exercised | reviewer ran no integration run (one lane at a time); the run read here recorded them NOT-EXERCISED with the screen locked (../rvf1-verifier/screen-state.txt: com.apple.loginwindow) |

Findings:
- **R2-235-1** (should-fix) The recorded decision 'only a call on the page's session can be Loading' (DECISIONS.md #235 entry; DESIGN-abx.md) is pinned by no committed test. Replacing `why = Loading if self.sid == self.top.sid else TimeoutError` with `why = Loading` keeps all 774 unit tests green. If it regresses, a call on an out-of-process iframe's session that a busy frame holds while the top page draws becomes Loading: Tab.read swallows it, so `wait`/`snapshot` treat a hung frame as a loading page instead of main's exit-3 hand-off. The verifier proved the rule only with an uncommitted stub (rvf1-verifier/probe-per-call.txt). — mutation-oopif.txt
- **R2-235-2** (should-fix) Readying a still-loading tab right after Page.navigate (DECISIONS.md #235 'open leaves a tab that is still loading'; DESIGN-abx.md: without it the new page starts hidden, its window 0x0, TELLS A12) is pinned by no test for the Loading case. Changing the handler to `doc, self.unready = None, isinstance(e, Crashed)`, so a loading tab is never readied, keeps all 774 unit tests green. test_open_leaves_a_page_whose_site_never_answers (abx/tests/test_slow_page.py:200) and integration check 219 assert only exit 0 and the url= line. The crashed case has this guard (test_hung_page.py:132), and the loading case has none. — mutation-unready.txt

### c2-coder — coder round 2

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (9: launch restore, focus steal, five new-tab restores, the #233 prerender check, the #350 frontmost check)", "tests untouched, merge conflict resolution: git show --remerge-diff 483e43fe changes 4 lines of stealth-check/t_abx.py, the ALL_CHECKS index of #235's four check() calls (216..219 -> 226..229), because main's #233/#345/#346/#350 checks took 216..225; check texts and conditions unchanged. A changed test line needs a ruling from this round's verifier in DECISIONS.md, which the coder may not give"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ebd4eadb (origin/main 84774172 merged in as 483e43fe, plus the two new tests): 858 passed | pass | `c2-coder/rebased-tests.txt` |
| unit suite on the merge alone (483e43fe, before the new tests): 856 passed | pass | `c2-coder/merge-pytest.txt` |
| R2-235-1 test is red under the r2-review mutation (Tab.send: `why = Loading` for every session): test_a_frame_that_stops_answering_while_the_page_draws_is_handed_off_not_called_loading gets exit 1 `the page is still loading` against exit 3; green at the head | pass | `c2-coder/mutation-oopif.txt` |
| R2-235-2 test is red under the r2-review mutation (Run.act readies only a crashed tab): the call after Page.navigate is Page.createIsolatedWorld, not Emulation.setFocusEmulationEnabled; green at the head | pass | `c2-coder/mutation-unready.txt` |
| integration t_abx.py at ebd4eadb, lane ports 9341/8781, screen locked, load { 3.95 4.76 4.22 }: 226 PASS, 1 FAIL, 9 not exercised, exit 1. The one FAIL is check 113 (#164 V1), open issue #209: the key window caught the previous `type`'s last keyup ('u','e','latefield'), a race in the harness that main's code loses as well (see the main-vs-branch checks). Every other check passes, including #235's four (226-229) and main's #233/#345/#346/#350 checks that are not lock-forced | pass | `c2-coder/integration.txt` |
| issue proof (Done-when) at ebd4eadb: `click` to a page answering after 17 s exits 0 in 18.2 s; then `back` to it after the cookie page exits 0 in 17.2 s with `settle: timeout` and url=/slow17, and the server saw /slow17 twice (integration.txt lines 193-194); a JS alert the page opens during `wait` still hands wait and the next open off with exit 3 (line 185); #185's test_hung_page_hands_off_with_exit_3 passes in the unit suite | pass | `c2-coder/integration.txt` |
| focus and frontmost checks of the integration run (9: launch restore, focus steal, five new-tab restores, the #233 prerender check, the #350 frontmost check) | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt); t_abx.py records them as NOT-EXERCISED |
| main-vs-branch regression run, integration per check: against main's code (evidence/issues/350-tabs-list/rf1-coder/integration.txt at 11327f3f, whose abx/, stealth-check/ and skills/ equal origin/main 84774172), the only differences are #235's four added checks (PASS); main passes no check the branch fails, and check 113 fails in both runs | pass | `c2-coder/integration-vs-main.txt` |
| main-vs-branch, check 113 repeated with its own commands and key window (flake113/repro.py, throwaway Chrome 9342, server 8795): branch fails 1 of 3, then main 1 of 3, branch 1 of 3, main 3 of 3 (main 4 of 6, branch 2 of 6); every failure has a gap under the 300 ms lead pad between the first type's last keyup and the second type's start (192-256 ms), every pass a gap over it (305-393 ms) | pass | `c2-coder/flake113/main-vs-branch.txt` |
| tests untouched, branch's own commits: git log -p --first-parent --no-merges b6c6578e~1..HEAD -- abx/tests stealth-check/t_abx.py adds 398 lines and removes or changes none (this round adds 54, in ebd4eadb) | pass | `c2-coder/tests-diff.txt` |
| tests untouched, merge conflict resolution: git show --remerge-diff 483e43fe changes 4 lines of stealth-check/t_abx.py, the ALL_CHECKS index of #235's four check() calls (216..219 -> 226..229), because main's #233/#345/#346/#350 checks took 216..225; check texts and conditions unchanged. A changed test line needs a ruling from this round's verifier in DECISIONS.md, which the coder may not give | not-exercised | ruling due from the c2 verifier (tests-diff.txt, second half; DECISIONS.md #235 entry, 'Merge of main in loop 5') |
| no CDP method off the allowlist: this round's own commit touches tests only; the only CDP method on + lines of git diff origin/main HEAD -- abx/abx is Page.captureScreenshot, on the allowlist; test_allowlist.py and TELLS.md equal main's | pass | `c2-coder/cdp-methods.txt` |

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (9: launch restore, focus steal, five new-tab restores, the #233 prerender check, the #350 frontmost check), in both the branch and the main run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 42a7f022 (origin/main 84774172 already merged as 483e43fe): 858 passed | pass | `r4-verifier/pytest.txt` |
| integration t_abx.py at HEAD 42a7f022, lane ports 9343/8781, screen locked, load { 2.46 3.41 3.92 } at start: 227 PASS, 0 FAIL, 9 not exercised, exit 0 | pass | `r4-verifier/integration.txt` |
| issue proof (Done-when) at HEAD: click to a page answering after 17 s exits 0 (18.2 s, url=/slow17); after the cookie page, back exits 0 in 17.2 s with `settle: timeout` and url=/slow17, server saw /slow17 twice (integration.txt line 194); open past 30 s exits 1 `still loading` then wait exits 0 (line 195); open leaves a never-answering site (line 196); a JS alert opened during `wait` still hands off with exit 3 (line 185); #185's test_hung_page_hands_off_with_exit_3 passes (hung-page-185.txt, 2 selected 2 passed) | pass | `r4-verifier/integration.txt` |
| main-vs-branch regression run: the branch's t_abx.py run against origin/main 84774172's abx/ (git archive into scratch), same ports, screen locked: main 223 PASS 4 FAIL, branch 227 PASS 0 FAIL; the only differing checks are #235's four, which main fails with the issue's bug (click exit 3 at 16.4 s, back exit 3 at 15.6 s, open exit 3 at 31.7 s, open /after exit 3); main passes no check the branch fails | pass | `r4-verifier/main-vs-branch.txt` |
| tests untouched: branch's own commits b6c6578e~1..HEAD add 398 test lines and remove or change none; the merge 483e43fe changes 5 #235-added lines of t_abx.py (ALL_CHECKS[216..219] -> [226..229] in four check() calls, run-order comment 12i -> 12k), keeps every line main added, and adds no other non-blank line; ALL_CHECKS[226..229] are the #235 texts; ruled accepted by this verifier in DECISIONS.md (#235 entry, 'Ruling on the merge's test changes') | pass | `r4-verifier/tests-diff.txt` |
| focus and frontmost checks of the integration run (9: launch restore, focus steal, five new-tab restores, the #233 prerender check, the #350 frontmost check), in both the branch and the main run | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-main.txt); t_abx.py records them NOT-EXERCISED |

### r1-review2 — correctness-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["integration run and issue proof at this head, run by this reviewer"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 7a8bdf61 (origin/main 84774172 already merged as 483e43fe): 858 passed | pass | `r1-review2/pytest.txt` |
| tests untouched: the branch's own commits b6c6578e..HEAD add 149 test lines after the tests commit and remove or change none; the merge 483e43fe's resolution changes only #235's own ALL_CHECKS indexes 216..219 -> 226..229 and the 12i -> 12k comment, ruled accepted in DECISIONS.md (#235 entry, r4 verifier); git diff origin/main...HEAD removes 0 test lines | pass | `r1-review2/tests-diff.txt` |
| no CDP method off the allowlist: the only CDP method on + lines of the abx/abx diff is Page.captureScreenshot, already on test_allowlist.py; test_allowlist.py and TELLS.md equal main's; HEAD differs from the r4-verified 42a7f022 only in DECISIONS.md and evidence | pass | `r1-review2/cdp-methods.txt` |
| integration run and issue proof at this head, run by this reviewer | not-exercised | reviewer round, not run here: abx/ and stealth-check/ at HEAD equal 42a7f022 (cdp-methods.txt, last block), where ../r4-verifier/integration.txt shows 227 PASS 0 FAIL with the Done-when lines 194-197 and the dialog hand-off line 185 passing; opened and confirmed |
