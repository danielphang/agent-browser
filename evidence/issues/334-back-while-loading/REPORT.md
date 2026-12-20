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

## Fix wave 1: a restored page keeps the site's backoff streak

The round 1 verifier found a gap (V334-1). After `back` from a tab still loading or crashed, a page Chrome restored
from its back/forward cache ended the site's 429/503 backoff streak, though the site got no request. In such a tab
`act` cannot read the document it leaves, so the restore test from #285 had nothing to order the landing page
against. Now, when `open` or `back` went on in such a tab (`Run.unready`), `check_status` lets the page's own clock
decide alone. A page that began before the command was restored, and the streak stays. A page `open` or `back`
fetches begins during the act, and its status still counts. The verifier proposed keying the test on the missing
document; DECISIONS.md (the #334 entry) says why it keys on `unready`.

Main, the branch before the fix and the branch after it ran the same paced flows through the CLI on a real Chrome
(`rf1-coder/main-vs-branch.txt`). The harness set each site's streak to 2, then read the landing page's navigation
entry and age, and the server logged every request:

| flow | main | before the fix | after the fix (two runs) |
|---|---|---|---|
| `back` from a loading tab to a no-store page the back/forward cache restores (no request) | exit 1, streak 2 | exit 0, streak ended | exit 0, streak 2 (both runs) |
| the same to a cacheable page (`/bf/a`) | exit 1, streak 2 | restored, streak ended | run 1: from the HTTP cache, streak 2 (#285 rule); run 2: restored, streak 2 |
| `back` from a loading tab after a cookie change, so Chrome asks the site for `/a` again | exit 1, streak 2 | exit 0, streak ended | exit 0, streak ended |
| `open` from a loading tab (the site sends `/b`) | streak ended | streak ended | streak ended |
| three `back` controls from a loaded tab (two restores, one refetch) | 2, 2, ended | same | same |

The unit test drives `abx back` in a fake loading tab and a fake crashed tab on a paced site. A landing page whose
clock reads a minute keeps the streak; one whose clock reads 0 ends it. Both restored cases fail before the fix
(`rf1-coder/red.txt`).

## Unproven or not exercised

- The integration run's focus and frontmost checks: the screen was locked (`r1-coder/screen-state.txt`,
  `rf1-coder/screen-state.txt`).
- A 429 or 503 page itself after `back` from a loading tab: the repro serves 200 pages and sets the streak by hand.
- The path the `unready` key leaves as it was (an act whose first read times out, then goes on once the tab's slow
  navigation commits): read from the code, not reproduced.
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

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 661c52da: 1030 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 661c52da, lane A (CDP 9340, web 8771), screen locked: 258 PASS, 1 FAIL, 12 not exercised, exit 1. The FAIL is the #34 wait-popup check (#149), which runs before check 261 and in code the diff does not touch; 0 of 3 repeats of it fail (flake34/repeats.txt), so it is a flake by the workflow rule, commented on #340 | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost; integration.txt lists the 12 NOT-EXERCISED lines |
| issue proof, integration check 261 (#334): open /a, /b, /never exits [0, 0, 1] (30.3 s); back exits 0 in 31.3 s with url=http://127.0.0.1:8779/a | pass | `r1-verifier/integration.txt` |
| issue proof, unit: the three new cases fail on main's code (origin/main 2f200b32 with the branch's two test files copied in): 3 failed, 18 passed | pass | `r1-verifier/red.txt` |
| main vs branch through the CLI on a real Chrome, 11 flows (repro/repro.py, repro/repro_slowback.py). Pending open, pending link click, pending back, crashed tab, pending open after a same-document entry: main's back exits 1 in each; the branch's exits 0 and /json/list confirms the tab shows the url= it printed (/a, /a, /a, /a, /h), each landing page reading outerWidth 1200 (no A12 0x0). New tab still loading and first page still loading: identical on both. Back from a loading tab to an entry that never answers: both exit 1 still loading. No flow where main does better on the user-visible result | pass | `r1-verifier/main-vs-branch.txt` |
| tests-untouched: git diff 57468723..HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds 80 lines and removes or changes none; no merge commits, so no ruling is needed in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |

Findings:
- **V334-1** (should-fix) A back from a loading or crashed tab to a page Chrome restores without asking the site counts as an answer from the site and ends that site's 429/503 backoff streak. act passes doc_before=None, and the #285 restore test needs doc_before, so `restored` is False. In the repro the branch's back landed on p.localhost/bf/a with no request to the server and the streak went from 2 to none; the same restore from a loaded tab (ctl flow) kept it at 2. A site's next 429 then waits 2 min instead of 8. The coder named this residual in REPORT.md; the branch adds the path (main's back exits 1 there). — main-vs-branch.txt (## streak: branch backoff 2 -> null; ## ctl: 2 -> 2); repro/repro-branch.jsonl server_gets has no p.localhost GET after /never

### rf1-coder — coder (fix wave 1 after verify r1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave 1 after verify r1)", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with the fix (the tree committed as 4ae6a39d: tests commit 0faba377 + the fix): 1034 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 4ae6a39d, lane A (CDP 9342, web 8771), screen locked: 258 PASS, 1 FAIL, 12 not exercised, exit 1. The FAIL is the #34 wait-popup check (#149): the server logged no GET for /waitpopup.html?popup=1 (integration/headers.jsonl), in code the fix wave does not touch; 0 of 3 repeats fail (flake34/repeats.txt), so it is a flake by the workflow rule, commented on #340 | pass | `rf1-coder/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost; integration.txt lists the 12 NOT-EXERCISED lines |
| issue proof, integration check 261 (#334): open /a, /b, /never exits [0, 0, 1], then back exits 0 with url= of /a | pass | `rf1-coder/integration.txt` |
| V334-1 proof and main-vs-branch regression run through the CLI on a real Chrome, seven paced flows, streak set to 2 before the act: back from a loading tab to a page the back/forward cache restores (entry navigate, age 70.8 to 76.1 s, no GET) ends the streak before the fix in both restore flows and keeps it at 2 after (no-store flow in both after runs, /bf/a flow in after2; in after run 1 Chrome took /bf/a from its HTTP cache, transferSize 0, kept by the #285 rule). Main's back exits 1 there and keeps 2. Where the site answers (GET /a after a cookie change, open /b) the streak ends on the branch before and after; open /b ends it on main too. The three loaded-tab controls are identical on main, before and after (2, 2, ended) | pass | `rf1-coder/main-vs-branch.txt` |
| tests-untouched: git diff 57468723 HEAD -- abx/tests stealth-check/t_abx.py adds 40 lines to test_hung_page.py and removes or changes none; no merge commits, so no ruling is needed in DECISIONS.md | pass | `rf1-coder/tests-diff.txt` |
