# #336: a new tab whose page has not arrived is still loading, not about:blank

## What changed

On main, a click on a `target=_blank` link to a slow site printed `new tab: about:blank` and `url=about:blank title=`.
The next `snapshot` exited 0 with `about:blank · ` and nothing under it. Chrome answers reads in a new tab's empty
first document at once, so abx read that document as the page.

Until the tab's first page commits, that document's history entry has no URL. `Tab.location` now reads the history
entry when a page reads as about:blank, as it already did for Chrome's error page, and gives "" for such a tab. In
that tab:

- the click prints `new tab: <the URL the tab is loading>` and `url=? (page still loading; run snapshot)`;
- `snapshot` and `text` exit 1 with `error: the page is still loading …` until the page arrives, then read it as usual;
- `back` closes the tab and prints `closed tab: <the URL it was loading>`.

abx's own fresh window and a popup its opener writes into have the history entry `about:blank`, so they read as
before. SKILL.md (the `url=?` line), DESIGN-abx.md (new-tab adoption) and DECISIONS.md describe the change. No new CDP
method: `Page.getNavigationHistory` is on the allowlist, and Chrome answers it at once even while it holds the page.

## Proof

The same probe cases ran on a real Chrome 159 on main and on the branch (throwaway profile, local server;
`r1-coder/repro/main-vs-branch.txt`). Two cases differ, and every other line of output is the same:

| case | main | branch |
|---|---|---|
| `target=_blank` link to a page sent after 20 s | `new tab: about:blank`, `url=about:blank title=`; snapshot exit 0 `about:blank · ` | `new tab: /slow20`, `url=? (page still loading; run snapshot)`; snapshot exit 1 `the page is still loading`; once the page arrives, snapshot shows it |
| `target=_blank` link to a 204 No Content | `new tab: about:blank`, `url=about:blank title=`; snapshot exit 0 `about:blank · ` | `new tab: /204`, `url=?`; snapshot exit 1 `the page is still loading` |

Integration checks 259 and 260 in `t_abx.py` run the issue's flow on a local site that holds the new tab's page until
the check lets it go. They pass on the branch and fail with main's abx (`r1-coder/red-integration.txt`). Five of the
seven cases in `test_new_tab_loading.py` fail on main, for the click, `snapshot`, `text` and `back`
(`r1-coder/red.txt`).

## Decisions made without you

- A new tab whose link answers 204 No Content never commits a page. Chrome keeps the same empty document and history
  entry there, so abx says that tab is still loading until the agent leaves it with `back` or `open`. Main said
  about:blank.
- `snapshot` and `text` exit 1 "still loading" whenever the page's url stays unreadable for 5 s. For `text` that
  includes a page Chrome holds for a pending navigation (#235), where main printed `ok` and no text
  (`r1-coder/red-text-held.txt`).
- Two existing test files gained lines and lost none. The fake tab in `test_open_url.py` answers
  `Page.getNavigationHistory`, and `test_slow_page.py` has the `text` case above.

All three are recorded in DECISIONS.md.

## Unproven or not exercised

- Focus and frontmost checks did not run: the screen was locked (`r1-coder/integration/screen-state.txt`). That
  includes the focus-restore check after the new #336 click.
- The integration run had one FAIL, the #34 popup check. The popup never reached the server, and 3 of 3 repeats of
  that check pass (`r1-coder/flake34/repeats.txt`), so it is a flake by the workflow's rule.
- The fix depends on Chrome giving the empty first document a history entry with no URL. The probe saw that on
  Chrome 159.0.8154.112 only.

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
