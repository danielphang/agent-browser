# #336: a new tab whose page has not arrived is still loading, not about:blank

## What changed

On main, a click on a `target=_blank` link to a slow site printed `new tab: about:blank` and `url=about:blank title=`.
The next `snapshot` exited 0 with `about:blank · ` and nothing under it. Chrome answers reads in a new tab's empty
first document at once, so abx read that document as the page.

Until the tab's first page commits, that document's history entry has no URL. `Tab.location` now reads the history
entry when a page reads as about:blank, as it already did for Chrome's error page, and gives "" for such a tab. In
that tab:

- the click prints `new tab: <the URL the tab is loading>` and `url=? (page still loading; run snapshot)`. Chrome
  lists a tab a page script opened at "", so for that tab the line is `new tab: ?`;
- `snapshot` and `text` exit 1 with `error: the page is still loading, or the link that opened this tab led to no
  page — run abx snapshot in a moment; abx back closes a tab a link opened` until the page arrives, then read it as
  usual;
- `back` closes the tab and prints `closed tab: <the URL it was loading>`, or `closed tab: ?` for a tab a page script
  opened.

abx's own fresh window and a popup its opener writes into have the history entry `about:blank`, so they read as
before. SKILL.md (the `url=?` line and the errors list), DESIGN-abx.md (new-tab adoption) and DECISIONS.md describe
the change. No new CDP method: `Page.getNavigationHistory` is on the allowlist, and Chrome answers it at once even
while it holds the page.

The fix wave after the r1 verifier changed two things. A tab a page script opened printed `new tab: ` and
`closed tab: ` with no URL, and now prints `?` there (finding V1). In a tab whose link answered 204 No Content, the
error said the site had not answered yet, though that tab's page never comes. The error now names that case and how
to leave the tab (finding V2).

## Proof

Probe cases ran on a real Chrome 159 on main and on the branch (throwaway profile, local server). The r1 coder ran 6
cases (`r1-coder/repro/main-vs-branch.txt`) and the r1 verifier 14 (`r1-verifier/repro/main-vs-branch.txt`). Output
differed only in the cases whose new tab had no page yet. The fix wave reran the verifier's probe for 5 cases at
37c6978d (`rf1-coder/repro/main-vs-branch.txt`). The three below differ, and `open about:blank` and 10 fresh agents
print the same on both.

| case | main | branch |
|---|---|---|
| `target=_blank` link to a page sent after 20 s | `new tab: about:blank`, `url=about:blank title=`; snapshot exit 0 `about:blank · `; `closed tab: about:blank` | `new tab: SITE/slow20`, `url=? (page still loading; run snapshot)`; snapshot and text exit 1 `the page is still loading, or …`; `closed tab: SITE/slow20` |
| a button whose script calls `window.open('/slow20')` | `new tab: about:blank`, `url=about:blank title=`; snapshot exit 0 `about:blank · `; `closed tab: about:blank` | `new tab: ?`, `url=?`; snapshot and text exit 1 `the page is still loading, or …`; `closed tab: ?` |
| `target=_blank` link to a 204 No Content | `new tab: about:blank`, `url=about:blank title=`; snapshot exit 0 `about:blank · `; `closed tab: about:blank` | `new tab: SITE/204`, `url=?`; snapshot and text exit 1 `the page is still loading, or the link that opened this tab led to no page …`; `closed tab: SITE/204` |

Once the slow page arrives, snapshot shows it (`r1-verifier/repro/vprobe-branch.txt`, case arrive). Integration
checks 259 and 260 in `t_abx.py` run the issue's flow on a local site that holds the new tab's page until the check
lets it go. They pass on the branch and fail with main's abx (`r1-coder/red-integration.txt`). Five of the first
seven cases in `test_new_tab_loading.py` fail on main (`r1-coder/red.txt`). The three cases the fix wave added fail
at 79151375, the tree before the fix wave (`rf1-coder/red.txt`).

After the fix wave, the r2 verifier reran all 15 probe cases on main b9638e64 and on the branch at 37c6978d
(`r2-verifier/repro/main-vs-branch.txt`). Output differs only in the 7 cases whose new tab has no page yet. In the
r2 verifier's integration run, checks 259 and 260 pass and the run has 258 PASS and 0 FAIL
(`r2-verifier/integration/integration.txt`, lines 224-225).

## Decisions made without you

- A new tab whose link answers 204 No Content never commits a page. Chrome keeps the same empty document and history
  entry there, so abx cannot tell it from a tab whose page is on its way. `snapshot` and `text` there exit 1 with the
  error above, which names both cases and says `abx back` closes the tab. Main said about:blank.
- A tab whose URL Chrome does not list shows `?` in the `new tab:` and `closed tab:` lines, as `url=?` does.
- `snapshot` and `text` exit 1 with that error whenever the page's url stays unreadable for 5 s. For `text` that
  includes a page Chrome holds for a pending navigation (#235), where main printed `ok` and no text
  (`r1-coder/red-text-held.txt`).
- Two existing test files gained lines and lost none. The fake tab in `test_open_url.py` answers
  `Page.getNavigationHistory`, and `test_slow_page.py` has the `text` case above.
- The new `text` case in `test_slow_page.py` went in above the last line of the older `snapshot` case, so the older
  case lost its `assert "not responding" not in out[0]`. The diff shows added lines only. The r2 verifier ruled it
  accepted: the older case's remaining assert already rules that message out (`r2-verifier/tests-untouched.txt`).
- The six open nits went to a follow-up issue (#416) at the merge, without a fix wave.

All six are recorded in DECISIONS.md. The fix wave's three cases in `test_new_tab_loading.py` are added lines only.

## Deferred

The follow-up issue (#416) holds every finding still open, each with its claim, evidence path and suggested fix:

- Put the moved `not responding` assert back in the older `test_slow_page.py` case (`r2-verifier/tests-untouched.txt`).
- In a tab that is not new, while Chrome holds a slow page, `text` gives the new-tab message and `snapshot` the #235
  message (R2-1, `r2-verifier/repro/held90-branch.txt`).
- SKILL.md does not say a slow download through a new tab shows as a tab still loading (V3,
  `r2-verifier/repro/main-vs-branch.txt`).
- Review nits on a test docstring, the two spellings of an unknown URL and a DESIGN-abx.md sentence (RV1 to RV3,
  `r1-review/verdict.json`).

The review nit that this report's tables stopped at the fix wave (RV4) is fixed here. A popup its opener fills in
later still reads as about:blank on main and on the branch; it is a separate bug (#415), seen by the r1 verifier
(`r1-verifier/repro/vprobe-main.txt`, case openset).

## Unproven or not exercised

- Focus and frontmost checks did not run in any integration run: the screen was locked
  (`r2-verifier/integration/screen-state.txt`). That includes the focus-restore check after the #336 click. The diff
  changes `switch_to`, which runs when an act adopts a new tab, and the `back` line that also reads the frontmost app
  for `restore_front`.
- The r1 integration runs each had one FAIL, the #34 popup check, a flake by the workflow's rule (3 of 3 repeats pass;
  `r1-coder/flake34/repeats.txt`). The fix wave's runs had no FAIL (`rf1-coder/integration/integration.txt`,
  `r2-verifier/integration/integration.txt`).
- The fix depends on Chrome giving the empty first document a history entry with no URL, and on Chrome listing a tab
  a page script opened at "". The probes saw that on Chrome 159.0.8154.112 only.
- The reviewer did not run the integration test; the code it read is the code the r2 verifier's run tested.

## Gatekeeper

`r1-gatekeeper/gates.txt` holds the gate of every round: r1 coder `pass`, r1 verifier `pass-with-fixes`, rf1 coder
`pass`, r2 verifier `pass`, r1 review `pass`. Neither the last verifier nor the last reviewer has an open blocking
finding or a failed check. `git merge origin/main` found the branch up to date with main b9638e64.
The full unit suite on the branch after that merge passed: 1027 passed, exit 0 (`r1-gatekeeper/rebased-tests.txt`).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores including the new #336 click, abx tabs frontmost) and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at ec531b80: 1024 passed, exit 0 | pass | `r1-coder/pytest.txt` |
| integration t_abx.py, lane A (CDP 9335, web 8771) at ec531b80, screen locked: 257 PASS, 1 FAIL, 12 not exercised, exit 1. The FAIL is the #34 wait-popup check (tracked in #149): the server got no GET for /waitpopup.html?popup=1, so the popup never opened, before any code the diff changes runs. 0 of 3 repeats of that check fail (flake34/repeats.txt, each adopting the popup with `new tab: http://127.0.0.1:8771/waitpopup.html?popup=1`), so it is a flake by the workflow's rule, commented on #340 | pass | `r1-coder/integration/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores including the new #336 click, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: integration/screen-state.txt shows com.apple.loginwindow frontmost, and integration.txt lists 12 NOT-EXERCISED lines |
| issue proof, integration checks 259 and 260 (#336): `click` on a target=_blank link whose site holds the page prints `new tab: http://127.0.0.1:8780/held` and `url=? (page still loading; run snapshot)` in 3.3 s with no about:blank line; `snapshot` exits 1 `the page is still loading`; after the site sends the page, `wait --text` exits 0 with `url=http://127.0.0.1:8780/held` | pass | `r1-coder/integration/integration.txt` |
| the same two checks with abx/abx as on main (tree 9df696bc): both fail, the click printing `new tab: about:blank` and `url=about:blank title=` and snapshot exiting 0 with `about:blank ·` | pass | `r1-coder/red-integration.txt` |
| main vs branch on a real Chrome 159, 6 probe cases: only the slow new tab and the 204 new tab change (about:blank on main; `new tab: <url>`, `url=?` and snapshot exit 1 `still loading` on the branch, and the page reads once it arrives); a fast new tab, abx's own about:blank window and two opener-written popups print the same on both | pass | `r1-coder/repro/main-vs-branch.txt` |
| red: at the tests commit 910c3b66, 5 of the 7 cases in test_new_tab_loading.py fail with main's output (`new tab: about:blank`, `url=about:blank title=`, snapshot and text exit 0, `closed tab: about:blank`); the 2 guard cases pass | pass | `r1-coder/red.txt` |
| red: the added test_slow_page.py case (`text` on a page Chrome holds) fails on the tree before the fix (exit 0 where 1 is expected) | pass | `r1-coder/red-text-held.txt` |
| tests-untouched: git diff 910c3b66 -- abx/tests stealth-check/t_abx.py at ec531b80 adds 75 lines (test_open_url.py fake +2, test_slow_page.py +8, t_abx.py +65) and removes or changes none; no merge commits | pass | `r1-coder/tests-untouched.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (12 NOT-EXERCISED lines, including the focus restore after the new #336 click)"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 818dfc83: 1024 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 818dfc83, lane A (CDP 9335, web 8771-8780), screen locked: 257 PASS, 1 FAIL, 12 not exercised, exit 1. The one FAIL is the #34 wait-popup check: the server logged no GET for /waitpopup.html?popup=1 (integration/headers.jsonl has only /waitpopup.html), so the popup never opened and no code the diff changes ran for it; 0 of 3 repeats with the same check fail (flake34/repeats.txt), so it is a flake by the workflow's rule, commented on #340 | pass | `r1-verifier/integration/integration.txt` |
| focus and frontmost checks of the integration run (12 NOT-EXERCISED lines, including the focus restore after the new #336 click) | not-exercised | screen locked: integration/screen-state.txt shows com.apple.loginwindow frontmost |
| tests-untouched: since the tests commit 910c3b66 the branch adds 75 test lines (test_open_url.py +2, test_slow_page.py +8, t_abx.py +65) and removes or changes none; no merge commits. Nothing to rule in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (Done-when 2), integration checks 259 and 260: click on a target=_blank link whose site holds the page prints `new tab: http://127.0.0.1:8780/held` and `url=? (page still loading; run snapshot)`, no about:blank; snapshot exits 1 `the page is still loading`; after the site sends the page `wait --text` exits 0 with url=http://127.0.0.1:8780/held | pass | `r1-verifier/integration/integration.txt` |
| issue proof, verifier's own probe on a real Chrome 159 (CDP 9342, local site 8792), case blank and arrive: click prints `new tab: SITE/slow20` and `url=?`; tabs, snapshot and text exit 0/1/1 (`still loading`); back prints `closed tab: SITE/slow20`; 21 s later snapshot and text read the page | pass | `r1-verifier/repro/vprobe-branch.txt` |
| main-vs-branch regression run, 14 cases (slow new tab via target=_blank, rel=opener, window.open; leave it with open; popup filled in later; empty popup; link to about:blank; fast and slow download through a new tab; refused connection; 204; open about:blank; 10 fresh agents whose first command is snapshot or text): output differs only in the seven cases whose new tab has no page yet (blank, arrive, leave, jsopen, opener, dlslow, nocontent); every other case prints the same on both | pass | `r1-verifier/repro/main-vs-branch.txt` |

Findings:
- **V1** (should-fix) A page script's window.open('/slow20') opens a tab that Chrome lists at '' from its first listing, so both fallbacks are empty: the click prints `new tab: ` with no URL and `back` prints `closed tab: ` with no URL (main printed about:blank in both). SKILL.md's new sentence says `new tab:` names the URL the tab is loading, which does not hold for script-opened popups. The url=? line and the still-loading snapshot/text are right in this case. — repro/vprobe-branch.txt case jsopen (`new tab: ` and `closed tab: `); repro/jsopen-watch/probe-log.txt (Chrome lists the jsopen target at url='' at its first poll; the target=_blank tab is listed at /slow20 first); repro/main-vs-branch.txt hunk @@ -102
- **V2** (should-fix) A new tab whose link never commits a page (204 No Content) now reads as still loading forever: `snapshot` and `text` exit 1 `the page is still loading (the site has not answered yet) — run abx snapshot in a moment`, which is false there (the site answered), and an agent that follows it retries without end. Main printed `about:blank · `, which is true for that tab but names no URL. Chrome shows the 204 tab and a pending tab identically (history entry '', frame url '', same isolated-world read; r1-coder/repro/probe-main-edges.txt:86-87 vs probe-main-pending.txt:22-23), so the branch cannot tell them apart. Recorded by the coder in DECISIONS.md as a decision made without the user. Classed should-fix, not severity (a): on this case each side is wrong in one part (main names no URL and calls the tab about:blank; the branch names the URL and calls it loading); a gatekeeper who weighs the endless retry above the URL may read it as (a). — repro/vprobe-branch.txt and repro/vprobe-main.txt case nocontent; repro/main-vs-branch.txt hunk @@ -405

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores including the #336 click, abx tabs frontmost) and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 37c6978d: 1027 passed, exit 0 (1024 before the fix wave plus its 3 new cases) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py, lane A (CDP 9335, web 8771-8780) at 37c6978d, screen locked: 258 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `rf1-coder/integration/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores including the #336 click, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: integration/screen-state.txt shows com.apple.loginwindow frontmost, and integration.txt lists 12 NOT-EXERCISED lines |
| issue proof, integration checks 259 and 260 (#336) at 37c6978d: click prints `new tab: http://127.0.0.1:8780/held` and `url=? (page still loading; run snapshot)` with no about:blank line; snapshot exits 1 `error: the page is still loading, or the link that opened this tab led to no page — …`; after the site sends the page, `wait --text` exits 0 with url=http://127.0.0.1:8780/held | pass | `rf1-coder/integration/integration.txt` |
| main vs branch on a real Chrome 159 (CDP 9342, local site 8792), the r1 verifier's probe for cases jsopen, nocontent, blank, aboutblank and fresh: jsopen prints `new tab: ?` and `closed tab: ?` (r1: an empty URL; main: about:blank); nocontent and blank print the new error on snapshot and text and name the tab's URL; aboutblank and 10 fresh agents print the same on main and branch | pass | `rf1-coder/repro/main-vs-branch.txt` |
| red: at 79151375 (the tree before the fix wave) the 3 new cases fail: the click prints `new tab: ` with no URL, and snapshot and text in a tab with no page give the #235 message, which does not name a link that led to no page; the 7 earlier cases pass | pass | `rf1-coder/red.txt` |
| tests-untouched: git diff 910c3b66 37c6978d -- abx/tests stealth-check/t_abx.py adds 103 lines (test_new_tab_loading.py +28 in the fix wave, test_open_url.py +2, test_slow_page.py +8, t_abx.py +65) and removes or changes none; no merge commits | pass | `rf1-coder/tests-untouched.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (12 NOT EXERCISED lines, including the focus restore after the #336 click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 37c6978d (HEAD 89d39370 adds evidence only): 1027 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at HEAD, lane A (CDP 9335, web 8771-8780), screen locked, load 3.54 3.94 4.32: 258 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `r2-verifier/integration/integration.txt` |
| focus and frontmost checks of the integration run (12 NOT EXERCISED lines, including the focus restore after the #336 click) | not-exercised | screen locked: integration/screen-state.txt shows com.apple.loginwindow frontmost |
| issue proof (Done-when 2), integration lines 224-225: click on a target=_blank link whose site holds the page prints `new tab: http://127.0.0.1:8780/held` and `url=? (page still loading; run snapshot)`, no about:blank; snapshot exits 1 with the new `still loading, or the link ... led to no page` error; after the site answers, `wait --text` exits 0 with url=http://127.0.0.1:8780/held | pass | `r2-verifier/integration/integration.txt` |
| tests-untouched: since tests commit 910c3b66 the branch adds 103 test lines and removes none, no merge commits; the fix wave adds 28 lines to test_new_tab_loading.py only. One assert line moved out of an existing test_slow_page.py case by r1's insertion (ec531b80) is ruled in DECISIONS.md (r2 verifier ruling, accepted) | pass | `r2-verifier/tests-untouched.txt` |
| main-vs-branch regression run on a real Chrome (CDP 9342, local site 8792), main b9638e64 vs branch 37c6978d from git archive, all 15 cases (the r1 verifier's 14 plus held): output differs only in the 7 cases whose new tab has no page yet (blank, arrive, leave, jsopen, opener, dlslow, nocontent); aboutblank, fresh (10 agents), refused, download, openset, openempty, linkblank and held print the same on both | pass | `r2-verifier/repro/main-vs-branch.txt` |
| V1 re-check (fix wave): a window.open() tab prints `new tab: ?` and `back` prints `closed tab: ?` (r1: empty URL; main: about:blank); snapshot and text there exit 1 with the new error | pass | `r2-verifier/repro/vprobe-branch.txt` |
| V2 re-check (fix wave): a target=_blank link to a 204 prints `new tab: SITE/204`, `url=?`; snapshot and text exit 1 `the page is still loading, or the link that opened this tab led to no page — ...; abx back closes a tab a link opened`; back prints `closed tab: SITE/204` and returns to the opener | pass | `r2-verifier/repro/vprobe-branch.txt` |
| held90 (same tab, page sent after 90 s): main `text` exits 0 after 45 s with no text; branch `text` exits 1 after 15 s with the new error and `snapshot` exits 1 with the #235 message; back works on both | pass | `r2-verifier/repro/held90-branch.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py and the issue's proof (checks 259, 260)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 34e8a174 (code tree 37c6978d plus evidence commits): 1027 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched: git diff 910c3b66 HEAD -- abx/tests stealth-check/t_abx.py adds 103 lines and removes none; no merge commits. The one moved assert in test_slow_page.py is ruled in DECISIONS.md (r2 verifier) | pass | `r1-review/tests-untouched.txt` |
| integration t_abx.py and the issue's proof (checks 259, 260) | not-exercised | reviewer did not run it; HEAD differs from the r2 verifier's run only by evidence files. Read ../r2-verifier/integration/integration.txt:224-225: both #336 checks PASS (click prints `new tab: http://127.0.0.1:8780/held` and `url=? (page still loading; run snapshot)`; snapshot exits 1 with the new error; wait --text exits 0 with url=.../held) |
