# #334: `abx back` while a page is still loading

## What changed

On main, `abx back` in a tab Chrome holds for a pending navigation read the old page and readied the tab first. Both
calls were held until the new page committed, so `back` exited 1 `error: the page is still loading` after 30.3 s and
never navigated. In a crashed tab it exited 1 `error: the tab crashed` after 15.2 s. `open` already went on in both
tabs (#235, #289).

`Run.act` now lets `back` go on in those tabs too, and `back` readies the tab right after `Page.navigateToHistoryEntry`,
as `open` does after `Page.navigate`. Chrome answers the history calls and the focus emulation sent after them at once
in both tabs, and the page `back` lands on reads visible with its window size (`r1-coder/repro/spike_back.txt`). Every
other act still exits 1 in a loading tab. SKILL.md (the `back` bullet and the crashed-tab error), DESIGN-abx.md,
TELLS.md (A12) and DECISIONS.md describe the change. No new CDP method.

## Where `back` goes (decided without the user)

`back` keeps its rule: the entry before `Page.getNavigationHistory`'s `currentIndex`. A page a link click or `open` is
loading gets no history entry until it commits, and `currentIndex` stays on the page the tab shows, so `back` lands on
the page before that one. During a pending `back`, `currentIndex` is the entry that back goes to, so the next `back`
lands one entry before it (spike cases L, T and H). The issue says Chrome's GoBack during a pending new navigation
goes back from the last committed entry, which is the same entry. Staying on the page the tab shows would need a call
such as `Page.stopLoading`, which is off the allowlist. The `url=` line names the page `back` lands on. DECISIONS.md
records the choice and how to undo it.

## Proof

Main and the branch ran the same four flows through the CLI on a real Chrome 159 (throwaway profile, local server,
`r1-coder/main-vs-branch.txt`):

| flow | main `back` | branch `back` |
|---|---|---|
| `open` /a, /b, then `open` /never (exit 1, still loading) | exit 1 in 30.3 s, `the page is still loading` | exit 0 in 31.3 s, `url=…/a` |
| `open` /a, /b, `click` the link to /never (`url=?`) | exit 1 in 30.3 s, `the page is still loading` | exit 0 in 31.3 s, `url=…/a` |
| `open` /a, /once, /c, `back` (pending to /once, which never answers again), then `back` again | exit 1 in 30.3 s, `the page is still loading` | exit 0 in 31.3 s, `url=…/a` |
| `open` /a, /b, the harness crashes the tab | exit 1 in 15.2 s, `the tab crashed` | exit 0 in 16.2 s, `url=…/a` |

The integration run on the branch (`r1-coder/integration.txt`) adds check 261: after `open` /a and /b, `open` of a
page whose site never answers exits 1 in 30.2 s, then `back` exits 0 in 31.2 s with `url=http://127.0.0.1:8789/a`.
The run ends 258 PASS, 1 FAIL, 12 not exercised. The FAIL is the wait-popup check (#34, tracked in #149): its popup
never opened (the server logged no request for it), and 0 of 3 repeats fail (`r1-coder/flake34/repeats.txt`).

Unit tests drive `cli.main` against fake Chromes. In a tab whose pending navigation never commits, `back` exits 0 with
the url of the entry before the current one and sends `Emulation.setFocusEmulationEnabled` right after
`Page.navigateToHistoryEntry`; in a crashed tab it goes back. All three fail on main (`r1-coder/red.txt`). Without the
ready call after the navigation, the focus test fails (`r1-coder/mutation-ready.txt`).

## Unproven or not exercised

- The integration run's focus and frontmost checks: the screen was locked (`r1-coder/screen-state.txt`).
- A `back` from a loading or crashed tab to a page Chrome restores from its back/forward cache: `check_status` cannot
  read the old document there, so its restore test (#285) cannot hold and the restore counts as an answer from the
  site. In the click flow the branch's `back` landed on /a with no request for /a. The pacing effect is inferred from
  the code and was not run against a 429 site. Proposed as a follow-up issue.
- The two held calls (about 31 s) `back` still makes before it navigates in a loading tab: the open issue about that
  wait (#335).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 3a81041f (tests commit 57468723 + the fix): 1030 passed, exit 0 | pass | `r1-coder/unit.txt` |
| integration t_abx.py on lane A ports (CDP 9342, web 8781) at 3a81041f, screen locked: 258 PASS, 1 FAIL, 12 not exercised, exit 1. The FAIL is the #34 wait-popup check (tracked in #149): the server logged no GET for /waitpopup.html?popup=1, so the popup never opened, in code the diff does not touch. 0 of 3 repeats of that check fail (flake34/repeats.txt, each adopting the popup), so it is a flake by the workflow's rule | pass | `r1-coder/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: r1-coder/screen-state.txt shows com.apple.loginwindow frontmost, and integration.txt lists 12 NOT-EXERCISED lines |
| issue proof, integration check 261 (#334): `open` /a, /b, then `open` /never exits [0, 0, 1] (30.2 s, still loading); `back` exits 0 in 31.2 s with `url=http://127.0.0.1:8789/a title=/a` | pass | `r1-coder/integration.txt` |
| main vs branch through the CLI on a real Chrome 159, four flows (pending `open`, pending link click, pending `back`, crashed tab): main's `back` exits 1 in each (30.3 s, 30.3 s, 30.3 s still loading; 15.2 s tab crashed); the branch's exits 0 with `url=…/a`, the entry before the one Chrome marks current (31.3 s, 31.3 s, 31.3 s, 16.2 s); every other command prints the same on both | pass | `r1-coder/main-vs-branch.txt` |
| red: at the tests commit 57468723 (main's code), the three new unit cases fail with main's output (exit 1 `the page is still loading`, exit 1 `the tab crashed`); 1027 others pass | pass | `r1-coder/red.txt` |
| mutation: without `if self.unready: await self.ready_tab()` after Page.navigateToHistoryEntry, the focus-emulation case fails (the next call is Page.createIsolatedWorld) | pass | `r1-coder/mutation-ready.txt` |
| tests-untouched: git diff 57468723 -- abx/tests stealth-check/t_abx.py at the fix is empty; the tests commit adds 80 lines to main's tests (test_hung_page.py +23, test_slow_page.py +41, t_abx.py +16) and removes or changes none; no merge commits | pass | `r1-coder/tests-diff.txt` |
