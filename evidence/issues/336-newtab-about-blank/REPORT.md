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

All four are recorded in DECISIONS.md. The fix wave's three cases in `test_new_tab_loading.py` are added lines only.

## Unproven or not exercised

- Focus and frontmost checks did not run in any integration run: the screen was locked
  (`rf1-coder/integration/screen-state.txt`). That includes the focus-restore check after the #336 click.
- The r1 integration runs each had one FAIL, the #34 popup check, a flake by the workflow's rule (3 of 3 repeats pass;
  `r1-coder/flake34/repeats.txt`). The fix wave's run had no FAIL (`rf1-coder/integration/integration.txt`).
- The fix depends on Chrome giving the empty first document a history entry with no URL, and on Chrome listing a tab
  a page script opened at "". The probes saw that on Chrome 159.0.8154.112 only.
- The r1 verifier's doc note on a slow download through a new tab (V3, a nit) was not part of the fix wave, and
  SKILL.md does not cover that case yet.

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
