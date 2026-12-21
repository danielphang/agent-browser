# #361 Compare-in-tabs journey: three deals in new tabs, a slow and a redirecting detail page, a five-deep chain

## What changed

Three local pages and one `stealth-check/t_abx.py` section (`check_tabs_journey`, checks 278 to 281). No abx code
changed (`r1-coder/abx-vs-main.txt`).

- `stealth-check/www/tabsjourney.html` lists three hotels, each with a `View deal` link (`target=_blank`).
- `stealth-check/www/tabsdetail.html?id=N` shows one hotel's price and rating: Harbor View Hotel $212 and 8.7, Old
  Town Inn $164 and 9.1, Canal Suites $238 and 7.9. Old Town Inn draws its price 5 s after load. Canal Suites first
  redirects once with `location.replace` and loads `probe.js` only on the page it lands on.
- `stealth-check/www/chain.html?n=1` to `n=5` each open the next page in a new tab.

The journey runs as its own agent (`tj`) after the action-log check. On each of 2 fresh loads of tabsjourney.html it
runs `snapshot`, `click` on a View deal link, `wait --text "per night"`, `snapshot` and `back` for each of the three
deals. It then opens chain.html?n=1, clicks Next tab four times and runs `back` four times, with `abx tabs` after
each click and each back. `abx tabs` (#350) is on main, so the chain check asserts the whole listing after each
step. The harness waits 1 s after each of the 53 commands, so the focus check reads the front app 0.7 to 1.0 s after
each one.

## Proof

- Deals: in 2 of 2 fresh loads, each `click` prints `new tab:` with that deal's page (`?id=3&r=1` for the deal
  that redirects), the snapshot after `wait` reads $212 and 8.7, $164 and 9.1, $238 and 7.9, and each `back` prints
  `closed tab:` with the same URL and then `url=…/tabsjourney.html?tag=tj0` (or `tj1`) `title=Hotel results`
  (check 278). The check compares these lines exactly, so it fails if abx names the redirect's first URL `?id=3`
  (review R1, `rvf1-coder/stale-url.txt`).
- Chain: four clicks print `new tab:` for n=2 to n=5, and four `back`s print `closed tab:` for n=5 to n=2, each
  followed by `url=` of the page before it, the last `url=…/chain.html?n=1 title=Chain 1`. `abx tabs` lists 2, 3, 4
  and 5 tabs after the clicks and 4, 3, 2 and 1 after the backs, the last one marked `(current)` (check 279).
- The slow deal: `click` returns about 2.5 s after the page's request, and `wait --text "per night"` then waits
  1.65 to 1.67 s for the price (`r1-coder/slow-wait.txt`).
- Each check fails when the behaviour it covers breaks: `wait` returning at once, `back` closing without
  `closed tab:`, `abx tabs` without `(current)`, `click` not switching to the new tab, the slow price never drawn,
  and deal pages without the probe (`r1-coder/mutation.txt`, `r1-coder/mutation2.txt`).
- The full `t_abx.py` run in lane A2 at `fc38ee37`: 278 PASS, 0 FAIL, 23 not exercised, exit 0. The probe-wide B5,
  A11 and B3 checks list all 13 fixture loads (`r1-coder/integration.txt`). Unit suite: 1047 passed
  (`r1-coder/unit.txt`). After the R1 fix, at `5c2e550a`: the same 278 PASS, 0 FAIL, 23 not exercised, exit 0
  (`rvf1-coder/integration.txt`), and 1047 passed (`rvf1-coder/unit.txt`).
- abx printed no error on the way, so this change files no defect issue.

## Decisions made without you

`DECISIONS.md`, "#361: the compare-in-tabs journey's price delay, …":

- The slow deal draws its price 5 s after load. The issue asked for 2 s. With 2 s, `click` returned 2.82 s after the
  page's request, after the price was drawn, and `wait` returned in 0.13 to 0.14 s, so the check could not tell a
  working `wait` from one that returns at once (`r1-coder/trial-2s.txt`, `r1-coder/slow-wait.txt`).
- The redirect's first page loads no probe. A static script tag there posted no row in 2 of 2 loads (the sixth
  mutation in `r1-coder/mutation.txt`, marked UNEXPECTED there), so this guards a race no run has shown.
- A fourth check (281), past the Done-when, asserts that the fixture pages post probe rows, so the probe-wide checks
  cover them.

## Unproven or not exercised

- The focus check (280) and the run's other focus and frontmost checks: the screen was locked for every run
  (`r1-coder/screen-state*.txt`), so they are `not-exercised`.
- The chain runs once per integration run, as the Done-when asks.
- The R1 fix changes test lines in check 278 (`rvf1-coder/tests-untouched.txt`). The verifier of the next
  round rules them in `DECISIONS.md`.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus check 280 and the run's other focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at fc38ee37: 1047 passed, exit 0 | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at fc38ee37, screen locked: 278 PASS, 0 FAIL, 23 not exercised, exit 0; the 23 are the run's 12 lock-forced focus and prerender checks plus this journey's focus check and the new-tab restore check of its 10 new-tab clicks | pass | `r1-coder/integration.txt` |
| issue proof, deals (check 278, integration.txt line 236): in 2 of 2 fresh loads of tabsjourney.html all 15 commands per load exit 0; each click prints new tab: with tabsdetail.html?id=1, ?id=2, ?id=3&r=1; the snapshots read ($212, 8.7), ($164, 9.1), ($238, 7.9); each back prints closed tab: of that deal and then url=.../tabsjourney.html?tag=tj0 (tj1) title=Hotel results | pass | `r1-coder/integration.txt` |
| issue proof, chain (check 279, integration.txt line 237): four clicks from chain.html?n=1 print new tab: n=2 to n=5; four backs print closed tab: n=5 to n=2, each then url= of the page before, the last url=.../chain.html?n=1 title=Chain 1; abx tabs after each step equals the expected listing of 2, 3, 4, 5, 4, 3, 2, 1 tabs with the last one (current); steps differing=[] | pass | `r1-coder/integration.txt` |
| issue proof, the fixture pages feed the probe-wide checks (check 281, line 239): 2 tabsjourney.html loads (tj0, tj1), 6 tabsdetail.html loads and 5 chain.html loads post probe rows; B5, A11 and B3 (lines 253, 259, 260) list all 13 loads and pass | pass | `r1-coder/integration.txt` |
| the slow deal: click returns 2.51 to 2.57 s after the page's GET (3.21 s after it started when Chrome took the page from its cache), then wait --text "per night" waits 1.65 to 1.67 s for the price, in the full run and both runs of the check alone; with the issue's 2 s timer it returned in 0.13 to 0.14 s | pass | `r1-coder/slow-wait.txt` |
| the check alone, 2 of 2 runs at the tests commit plus the fixture: 3 PASS, 0 FAIL, focus check not exercised | pass | `r1-coder/alone1.txt` |
| red: at the tests commit 1860a8c9 with the three fixture pages absent, checks 278, 279 and 281 fail on the server's 404 pages | pass | `r1-coder/red.txt` |
| each check fails when its behaviour breaks: wait returning at once fails 278; back without closed tab: fails 278 and 279; abx tabs without (current) fails 279; click not switching to the new tab fails 278 and 279; the slow price never drawn fails 278; deal pages without the probe fail 281 (mutation2.txt); a static probe tag on the redirect's first page fails nothing, since that page posted no row (marked UNEXPECTED, recorded in DECISIONS.md); files restored after | pass | `r1-coder/mutation.txt` |
| tests-untouched: git diff 1860a8c9 -- abx/tests stealth-check/t_abx.py is empty at fc38ee37; the tests commit adds 104 lines and removes none; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| main-vs-branch: no file under abx/ differs from origin/main, so the integration run at this head runs main's abx | pass | `r1-coder/abx-vs-main.txt` |
| focus check 280 and the run's other focus and frontmost checks | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-start.txt) |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["the journey's focus check (280) and the run's other focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 623c7c76: 1047 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 623c7c76, screen locked, loadavg 3.02 4.93 5.45: 278 PASS, 0 FAIL, 23 not exercised, exit 0; the 23 are lock-forced focus, frontmost and prerender checks (18 of them the new-tab restore check, 10 of those from this journey's clicks) | pass | `r1-verifier/integration.txt` |
| tests-untouched: git diff 1860a8c9 HEAD -- abx/tests stealth-check/t_abx.py is empty; the branch removes or changes no test line against main (104 added, 0 removed); no merge commits; no file under abx/ differs from main | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, deals (check 278): in each of 4 separate runs (full run line 236, alone-branch, alone-main, nopause), on 2 fresh loads of tabsjourney.html, every click prints new tab: tabsdetail.html?id=1, ?id=2, ?id=3&r=1, the snapshot after wait reads ($212, 8.7), ($164, 9.1), ($238, 7.9), and each back prints closed tab: of that deal then url=.../tabsjourney.html?tag=tj0 (tj1) title=Hotel results; the slow deal's wait --text 'per night' takes 1.65 to 1.66 s with the 1 s pause and 2.55 s without it, so wait did wait for the price (timing.txt) | pass | `r1-verifier/integration.txt` |
| issue proof, chain (check 279): in the same 4 runs, four clicks from chain.html?n=1 print new tab: n=2 to n=5, four backs print closed tab: n=5 to n=2 each then url= of the page before, the last url=.../chain.html?n=1 title=Chain 1, and abx tabs after each step equals the 2, 3, 4, 5, 4, 3, 2, 1-tab listing with the last tab (current): steps differing=[] | pass | `r1-verifier/integration.txt` |
| the fixture pages feed the probe-wide checks (check 281): 2 tabsjourney.html, 6 tabsdetail.html and 5 chain.html loads post probe rows; B5, A11 and B3 pass in the full run | pass | `r1-verifier/integration.txt` |
| main-vs-branch: check_tabs_journey alone on the branch and on origin/main ea107988's tree with the branch's t_abx.py and fixture pages copied in; abx trees identical, result lines identical (3 PASS, 0 FAIL, 1 not exercised each), every command, exit code and stdout line identical | pass | `r1-verifier/main-vs-branch.txt` |
| the journey's focus check (280) and the run's other focus and frontmost checks | not-exercised | screen locked before every run: frontmost app com.apple.loginwindow (screen-state-integration.txt, screen-state-alone-branch.txt, screen-state-alone-main.txt, screen-state-nopause.txt) |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["the journey's focus check (280)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests-untouched at 48877906: git diff 1860a8c9 HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits, the branch adds 104 test lines to t_abx.py and removes none; no file under abx/ changes and no CDP method is added to test_allowlist.py or TELLS.md | pass | `r1-review/tests-untouched.txt` |
| issue proof read from the raw run at 623c7c76 (code unchanged at 48877906): checks 278, 279, 281 PASS and 280 NOT-EXERCISED (screen locked), whole run 278 PASS 0 FAIL 23 not exercised exit 0 | pass | `r1-review/../r1-verifier/integration.txt` |
| the journey's focus check (280) | not-exercised | screen locked for every run: frontmost com.apple.loginwindow (../r1-verifier/screen-state-integration.txt); this reviewer ran no integration |

Findings:
- **R1** (should-fix) Check 278 matches `new tab:` and `closed tab:` with startswith on `tabsdetail.html?id={k+1}`. For the redirecting deal that prefix also matches the pre-redirect URL `?id=3`, so the check passes if abx reports the URL the tab left instead of `?id=3&r=1`, the stale-URL bug class #336 already shows for slow target=_blank pages. The redirect leg then proves only that snapshot reads the live page, not that click and back report where the tab is. — startswith-repro.txt: deal_ok's own source returns True for the run's output and also for the same output with `?id=3` in place of `?id=3&r=1`

### rvf1-coder — coder (review fix wave 1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (review fix wave 1)", "failed_checks": [], "not_exercised": ["tests-untouched diff 1860a8c9..HEAD: 5c2e550a changes check 278's description (3 lines out, 4 in) and deal_ok (4 lines out, 3 in), as review R1 asked; no merge commits", "focus check 280 and the run's other focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 5c2e550a: 1047 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 5c2e550a, screen locked: 278 PASS, 0 FAIL, 23 not exercised, exit 0 | pass | `rvf1-coder/integration.txt` |
| issue proof, deals (check 278, integration.txt line 236) with the exact comparison: in 2 of 2 fresh loads every command exits 0, new tab: and closed tab: name tabsdetail.html?id=1, ?id=2 and ?id=3&r=1, the snapshots read ($212, 8.7), ($164, 9.1), ($238, 7.9), and each back ends with url=.../tabsjourney.html?tag=tj0 (tj1) title=Hotel results | pass | `rvf1-coder/integration.txt` |
| issue proof, chain and probe rows (checks 279 and 281, integration.txt lines 237 and 239), unchanged code, still PASS | pass | `rvf1-coder/integration.txt` |
| main-vs-branch: no file under abx/ differs from origin/main ea107988, so this run exercises main's abx | pass | `rvf1-coder/abx-vs-main.txt` |
| tests-untouched diff 1860a8c9..HEAD: 5c2e550a changes check 278's description (3 lines out, 4 in) and deal_ok (4 lines out, 3 in), as review R1 asked; no merge commits | not-exercised | a changed test line is ruled by this round's verifier in DECISIONS.md, never the coder; the diff is in tests-untouched.txt |
| focus check 280 and the run's other focus and frontmost checks | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt) |
