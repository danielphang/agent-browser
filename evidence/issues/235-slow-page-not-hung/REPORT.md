# #235: a page still loading from a slow site is not handed off as hung

**Status (gatekeeper, loop 4).** Left open, PR ready (not draft). No blocking finding and no failed check. The last
review round (`r2-review`) has two `should-fix` findings, R2-235-1 and R2-235-2, and the review loop is below its cap,
so the merge rule sends them to a fix wave before any merge. Gates for every verdict: `gates.txt`.

**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads,
`Page.enable`, the AX tree, layout, hit tests) until the new page commits. It answers browser-side calls (history,
input, a screenshot) at once (`r1-coder/repro/spike_held.txt`, `spike_calls.txt`, `spike_order.txt`,
`spike_sequence.txt`). So a held read raised `TimeoutError` after 15 s, and `Run.main` took every `TimeoutError` for
a dialog or a hung page. A dialog also stops the screenshot, which is what tells the two apart.

**What changed** (commits `603b1331`, `3a1281e3`, `a9b7c62f`, fix wave `b9757c43`; tests `b6c6578e`, `23c6eab0`,
`8a0ecce0`, `6f03fdfb`).
- `Tab.send` judges a call that timed out once, where it timed out, by one `Page.captureScreenshot` (1 s) of the
  page, and raises the verdict as the exception's type: `Loading` (Chrome sends one), `Crashed` (refused at once) or
  a plain `TimeoutError` (none: held). `Tab.crashed` is gone. Only a call on the page's own session can be `Loading`.
- `Tab.read` rides `Loading` out, so `back`, `click` and `wait` no longer exit 3 on a slow page.
- `Run.main` maps the type: `Loading` is exit 1 `error: the page is still loading (the site has not answered yet) —
  run abx snapshot in a moment`, `Crashed` keeps #289's exit 1, any other `TimeoutError` exit 3.
- Fix wave 1 (R235-1): one judgment per timed-out call. A dialog-held `open` sends 1 screenshot where main sends 2
  and r1 sent 3, with the same exit codes and lines (`rvf1-verifier/probe-count.txt`).
- `wait` reads no frames, and takes no error screenshot, while the page itself can't be read (75.5 s → 15.2 s for
  `--timeout 5` on a site that never answers).
- `open` goes on in a tab that is still loading, as in a crashed one (#289), so an agent can leave a site that never
  answers. A tab a JS dialog holds still sends nothing and hands off.
- SKILL.md, DESIGN-abx.md, DECISIONS.md. No new CDP method (`Page.captureScreenshot` was already allowlisted,
  `r2-review/head-equivalence.txt`); TELLS.md unchanged.

**Proof.** Main `ec78c30a` vs branch, real CLI, local pages (`r1-coder/main-vs-branch.txt`):

| step | main | branch |
|---|---|---|
| `click` a link to a page answering after 17 s | exit 3, 16.4 s | exit 0, 18.2 s, url=/slow17 |
| `back` to it after a cookie made Chrome fetch it again (Done-when) | exit 3, 15.6 s | exit 0, 17.2 s, `settle: timeout`, url=/slow17 |
| `click` a link to a page answering after 35 s | exit 3, 16.0 s | exit 0, 35.6 s, `url=?` |
| `open` a page answering after 33 s (fresh window) | exit 3, 33.1 s | exit 1 `still loading`, 33.0 s |
| `wait --text` for that page's text | exit 0 | exit 0 |
| `wait --timeout 5` while a site never answers | exit 3, 15.2 s | exit 1 timeout, 15.2 s |
| `open` another page while a site never answers | exit 3, 15.3 s | exit 0, 31.4 s, url=/start |
| control: `wait` while a page's own alert is up | exit 3, 20.2 s | exit 3, 20.9 s |

Integration at `3fb6848a`, whose code equals the head's (`r2-review/head-equivalence.txt`): 219 PASS, 0 FAIL,
5 not exercised (`rvf1-verifier/integration.txt` line 906). Done-when checks (lines 184-185): `click` to a 17 s page
exit 0; `back` to it exit 0 with `url=/slow17`, server saw it twice. Widening (186-187) and the alert hand-off (181)
pass. Unit suite: 774 passed (`r2-review/pytest.txt`). Tests untouched: 344 lines added, 0 removed or changed, no
merge commits (`r2-review/tests-diff.txt`; re-run by the gatekeeper, same count), so no test-change ruling is due.

**Gatekeeper spot check.** Opened `rvf1-verifier/integration.txt` (lines 181-187, SUMMARY 219/0/5, exit 0) and
`rvf1-verifier/screen-state.txt` (`com.apple.loginwindow`): they say what the verifier's verdict claims. Opened
`r2-review/mutation-unready.txt` and `mutation-oopif.txt`: each mutation leaves 774 passed, as R2-235-1/2 claim.

**Unproven / not exercised.**
- The 5 focus and frontmost checks of every integration run: the screen was locked (`rvf1-verifier/screen-state.txt`).
  The diff changes `Run.act`'s readying of a loading tab (focus emulation, TELLS A12), so this PR needs one unlocked
  `t_abx.py` run.
- Calls on an out-of-process iframe's own session keep main's behaviour (Chrome refuses a screenshot there). The rule
  is pinned by no test yet (R2-235-1).
- #331's exit 3 on a slow attachment is likely gone (inferred, not run); its missing `download:` line is untouched.

**Open for the next fix wave.**
- R2-235-1 (should-fix): no test pins "only a call on the page's session can be `Loading`"
  (`r2-review/mutation-oopif.txt`).
- R2-235-2 (should-fix): no test pins readying a still-loading tab right after `open`'s `Page.navigate`
  (`r2-review/mutation-unready.txt`).
- V235-1 (nit): a `snapshot` that rides out a held read stores `doc=None`, so the next act on its refs says
  `stale ref` (`r1-verifier/vrepro3-branch.jsonl`).
- R2-235-3 (nit, stale REPORT.md) is fixed by this report.

**Deferred, filed as follow-ups.** #334 (C235-2: `back` or any act but `open` started while a page is still loading
waits about 30 s and exits 1). #335 (C235-1 and R235-2: a held call costs its full 15 s before abx knows). #336 (on
main too: a `target=_blank` click to a slow site reports `url=about:blank`).

**Decisions made without you** (DECISIONS.md, #235 entry): only a call on the page's session can be `Loading`; a
call still held at its timeout is exit 1, not `url=?` and exit 0; `open` leaves a loading tab; `wait` skips frames and
the error screenshot while the page can't be read; one judgment per timed-out call (fix wave 1).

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
