# #290 A click or open that downloads a file says so

**What changed.** An act whose navigation becomes a download now prints `download: <suggested name> (<state>)` before
the `url=` line and exits 0. The tab keeps its page. On main, `click` printed a bare `ok`, and `open` failed with
`error: navigation failed: net::ERR_ABORTED` (exit 1). In both cases Chrome had already saved the file, so each retry
saved another copy.
`open` reads `isDownload` from `Page.navigate`'s answer. `ERR_ABORTED` without it (an HTTP 204) still fails. `Run.main`
records `Page.downloadWillBegin` through a handler. `act` then waits up to 15 s for that download's
`Page.downloadProgress` to end, and `CDP.event` gained a `where` filter on params for that wait. No CDP command is
added; the two events are only read (TELLS B15). SKILL.md explains what the line means, where the file goes (the agent
Chrome's download folder, `~/Downloads` unless changed), and never to repeat the act.

**Proof it works.**
- Done-when 1 (unit): `test_download.py` drives `cli.main` over abx's real CDP class and a fake websocket that replays
  Chrome 158's download messages. `click` and `open` print exactly `ok` / `download: statement.csv (completed)` /
  `url=…` and exit 0. The tests were red on main for the two download cases (`r1-coder/red.txt`) and pass at the final
  code (`r2-review/proof-unit.txt`).
- Done-when 2 (integration): the `t_abx.py` checks "download: a click on dl.html's link to statement.csv …" and
  "download: `abx open` of statement.csv …" pass in the verifier's run (`r1-verifier/integration.txt` lines 181-182).
  Each prints the `download:` line, exits 0, causes one GET and saves exactly one 26-byte file in the run's download
  folder, and `~/Downloads` gains none. The run totals 215 PASS, 0 FAIL, exit 0.
- Main vs branch on 9 steps (`r1-coder/main-vs-branch.txt`, `r1-verifier/repro/paths.txt`): main does better on none.
- Full unit suite: 764 passed at the final code (`r2-review/unit.txt`), and again after merging `origin/main`
  (`rebased-tests.txt`).
- Tests untouched: the tests commit 54030360 adds lines only, and no later first-parent commit touches `abx/tests` or
  `stealth-check/t_abx.py` (`r2-review/tests-untouched.txt`). The one fixture change after it (`server.py` sends the
  `.csv` `no-store`) is ruled in DECISIONS.md ("#290 r1 verifier: test-change ruling").
- Gates: every verdict in this folder gates `pass`, except r1-review's `pass-with-fixes`, whose should-fix R290-1 the
  fix wave closed (`gates.txt`, `rvf1-verifier/r290-1-recheck.txt`).

**Unproven or not exercised.**
- Focus checks (launch frontmost restore, focus steal, new-tab focus restore): the screen was locked during every
  integration run (`r1-verifier/screen-state.txt`: `com.apple.loginwindow`). The diff adds one call,
  `report_downloads()`, inside `act`'s `try` before the `finally` that runs `chrome.restore_front`. With no download it
  loops over an empty list; with one, it can hold the act up to 15 s before focus is restored. No launch code changes.
- Integration and main-vs-branch were not rerun after the fix wave. The fix wave and review round 2 changed only
  DECISIONS.md and TELLS.md; nothing under `abx/`, `stealth-check/` or `skills/` changed since 29e81b30, where the runs
  were taken (`rvf1-verifier/fix-wave-diff.txt`).
- Not measured: what Chrome sends for a download it holds for the user to keep (a file Safe Browsing flags).

**Deferred.**
- #330: a download a page starts in a new tab (`target=_blank`) is saved with a plain `ok`, as on main (C290-2).
- #331: an attachment the server answers after more than 15 s exits 3 and is then saved silently, as on main (V290-1).
- #332: four nits (R2-290-1, R290-2, V290-2, RVF1-V1).

**Decisions made without you** (DECISIONS.md, "#290"):
- `open` reads `isDownload` instead of matching ERR_ABORTED to any download event.
- Downloads are recorded by a handler, because 33 existing unit-test fakes have no `CDP.events`.
- An act waits up to 15 s for a download to finish.
- abx reads the Page download events, which Chrome 158 marks deprecated. The Browser ones would need
  `Browser.setDownloadBehavior`, a command abx never sends. If Chrome stops sending the Page events, a download is
  reported as a plain `ok` and the two download checks in `t_abx.py` fail (`rvf1-coder/repro/protocol_download.txt`).
- The harness writes the throwaway profile's Preferences, so downloads go to the run dir.
- After integration run 1, `server.py` sends the `.csv` fixture `no-store`. Chrome had served the second fetch from its
  cache (`r1-coder/repro/spike_cache.txt`). The check lines are unchanged.
- Gatekeeper: merged with the open nits filed as #332 rather than another fix wave (nits do not block, and the loop
  cap was not reached).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 54030360 with main's abx code: the 2 download tests fail for the bug (click prints a bare ok with no download line; open exits 1 `navigation failed: net::ERR_ABORTED`); the 2 guards (a plain click prints no download line, an ERR_ABORTED open with no download still fails) pass, as on main; 762 pass | pass | `r1-coder/red.txt` |
| full unit suite at 29e81b30: 764 passed | pass | `r1-coder/unit.txt` |
| issue proof Done-when 1 (unit): a fake websocket replaying Chrome 158's download messages makes `abx click` and `abx open` print exactly ok / `download: statement.csv (completed)` / url=, exit 0; open answered ERR_ABORTED without a download still exits 1; a click with no download prints no download line | pass | `r1-coder/proof-unit.txt` |
| issue proof Done-when 2 (integration checks 214 and 215, run 2 at 29e81b30): `abx click` on dl.html's link and `abx open` of statement.csv each print `download: statement.csv (completed)` and url=dl.html, exit 0, one server GET, exactly one new 26-byte file in the run's download folder, no statement* in ~/Downloads | pass | `r1-coder/integration.txt` |
| integration t_abx.py, lane A, screen locked, run 2 at 29e81b30: 215 PASS, 0 FAIL, 5 not exercised (focus checks), exit 0 | pass | `r1-coder/integration.txt` |
| no new tell on the download page: dl.html loads the probe; its rows read webdriver false, no cdpNow/cdpEver, no untrusted input, no globals, 0 hidden/unfocused inputs, the click had 56 moves and buttons 1, outer > inner; the probe-wide checks (A1, B1, C1, B2, B5, C2, C10, A4, A11, B3) pass in run 2 | pass | `r1-coder/dl-probe.txt` |
| main-vs-branch regression run: repro/e2e.py, 9 steps, main's abx (git archive 8c9f07af) vs the branch's abx code (same as 987ea274 and 29e81b30, abx/ unchanged since), own throwaway Chrome each: branch adds the download line on click (S1, and S6 with a 3 s server delay) and exits 0 on open (S2, S7) where main exits 1; a target=_blank download (S3), a 204 click (S4), a 204 open (S5, exit 1 on both), a plain link (S8) and a plain open (S9) match main; one GET and at most one file per step on both; ~/Downloads unchanged. Main does better on no step | pass | `r1-coder/main-vs-branch.txt` |
| mutation: with report_downloads' wait cut to 0.01 s (the state seen when the act ends), both download tests fail (`inProgress`); restored, they pass | pass | `r1-coder/mutation-wait.txt` |
| allowlist: abx/abx uses only the two download event names (cli.py); every token is allowlisted; no CDP command added | pass | `r1-coder/proof-unit.txt` |
| tests-untouched: `git diff 54030360 -- abx/tests stealth-check/t_abx.py` at 29e81b30 is empty; the tests commit itself has added lines only (0 removed or changed); no merge commits | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-1.txt show com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 1e40293a: 764 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 1e40293a, screen locked: 215 PASS, 0 FAIL, 5 not exercised (focus checks), exit 0; dl.html probe rows: webdriver false, no cdpNow/cdpEver, no untrusted input, no globals (dl-probe.txt) | pass | `r1-verifier/integration.txt` |
| issue Done-when 1: unit test with a fake download event prints `download: statement.csv (completed)` on click and open, open exits 0; mutations: dropping the isDownload condition fails the open case, dropping report_downloads fails both (mutations.txt) | pass | `r1-verifier/proof-unit.txt` |
| issue Done-when 2: integration checks 214/215 (lines 181-182): click and open each print `download: statement.csv (completed)`, exit 0, one GET, one new 26-byte file in the run's download folder, ~/Downloads unchanged; headers.jsonl has exactly 2 /statement.csv GETs | pass | `r1-verifier/integration.txt` |
| tests-untouched: no change to abx/tests or t_abx.py after tests commit 54030360, no merges, tests commit removes 0 lines; server.py fixture change ruled in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| main-vs-branch regression run on own throwaway Chrome (repro/paths.py, V1-V8; the run stopped at V9 on a repro ref-regex bug, rerun in paths-tail.txt): branch adds a correct download line on V1-V3 and V5-V8; on V4 (late download) both match; main does better on no step; ~/Downloads unchanged on both | pass | `r1-verifier/repro/paths.txt` |
| main-vs-branch tail rerun (V1, V9 iframe link, V10 open in a fresh tab, V11 open answered after 25 s, V12 plain link) | pass | `r1-verifier/repro/paths-tail.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lines 4, 227, 232-234 NOT-EXERCISED. The diff touches no launch or focus code |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue Done-when 2 (integration checks 214/215) and the main-vs-branch run: not rerun by the reviewer (not the integration lane); read the verifier's raw files instead: integration.txt lines 181-182 PASS with one GET and one 26-byte file each, 215 PASS 0 FAIL; paths.txt/paths-tail.txt show main better on no step"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 749e96b1: 764 passed | pass | `r1-review/unit.txt` |
| issue Done-when 1 (unit): test_download.py's 4 cases (click and open print `download: statement.csv (completed)`, exit 0; no-download guards) and test_allowlist.py pass at 749e96b1 | pass | `r1-review/proof-unit.txt` |
| tests-untouched at 749e96b1: no first-parent change to abx/tests or stealth-check/t_abx.py after tests commit 54030360, no merge commits, the tests commit removes 0 lines | pass | `r1-review/tests-untouched.txt` |
| issue Done-when 2 (integration checks 214/215) and the main-vs-branch run: not rerun by the reviewer (not the integration lane); read the verifier's raw files instead: integration.txt lines 181-182 PASS with one GET and one 26-byte file each, 215 PASS 0 FAIL; paths.txt/paths-tail.txt show main better on no step | not-exercised | reviewer role does not run t_abx.py (one lane at a time); see ../r1-verifier/integration.txt and ../r1-verifier/repro/paths.txt |

Findings:
- **R290-1** (should-fix) Both events the feature reads, Page.downloadWillBegin and Page.downloadProgress, are marked deprecated=True in Chrome 158's own protocol (the coder's spike printed it), and nothing in the change says so. The record covers only isDownload being experimental and says that if Chrome drops it `open` fails as on main. When Chrome drops the two Page events, the click falls back to main's bare `ok`, and `open` of an attachment exits 0 with a bare `ok` and no `download:` line, while SKILL.md says it prints one. A cold reader of DECISIONS/TELLS cannot see that risk or why the Browser events were not used. — deprecation.txt (spike_download.txt:79-80 `Page.downloadWillBegin: deprecated=True`, `Page.downloadProgress: deprecated=True`; 0 mentions of deprecat in the diff of DECISIONS.md, TELLS.md, DESIGN-abx.md, skills, and 0 in the PR body)

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py and the main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the worktree at 36df1449 plus the rvf1 docs edits (same tree as c8a7d5f9 for abx/ and tests): 764 passed | pass | `rvf1-coder/unit.txt` |
| issue Done-when 1 (unit): test_download.py's 4 cases (click and open print the download line and exit 0; the two no-download guards) and test_allowlist.py's 5 cases pass | pass | `rvf1-coder/proof-unit.txt` |
| tests-untouched at c8a7d5f9: no first-parent change to abx/tests or stealth-check/t_abx.py after tests commit 54030360, no merge commits; c8a7d5f9 changes only DECISIONS.md and TELLS.md | pass | `rvf1-coder/tests-untouched.txt` |
| integration t_abx.py and the main-vs-branch regression run | not-exercised | docs-only fix wave: c8a7d5f9 changes DECISIONS.md and TELLS.md and no code, test or fixture (tests-untouched.txt, git show --stat), so the browser behaviour is the one r1-verifier ran at 1e40293a (../r1-verifier/integration.txt) and r1-coder compared with main (../r1-coder/main-vs-branch.txt); the screen is also locked (screen-state.txt) |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify-after-review-fix-wave", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py and main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R290-1 fixed: the Page events' deprecation, why the Browser events are not used (they need Browser.setDownloadBehavior with eventsEnabled, confirmed from Chrome 158's protocol), and the consequence if Chrome stops sending them are now in DECISIONS.md #290, TELLS.md B15 residual (b), REPORT.md and the PR's Tradeoffs; each consequence claim matches the code | pass | `rvf1-verifier/r290-1-recheck.txt` |
| full unit suite at 01d4e88b: 764 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: no first-parent commit after tests commit 54030360 touches abx/tests or stealth-check/t_abx.py; no merge commits | pass | `rvf1-verifier/tests-untouched.txt` |
| integration t_abx.py and main-vs-branch regression run | not-exercised | browser behaviour unchanged: the fix wave (36df1449..HEAD) changes only DECISIONS.md and TELLS.md, and nothing under abx/, stealth-check/ or skills/ changed since 29e81b30, the head of r1 integration run 2 (../r1-verifier/integration.txt: 215 PASS, 0 FAIL) and of ../r1-coder/main-vs-branch.txt (fix-wave-diff.txt) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue Done-when 2 (integration checks for click and open of statement.csv) and the main-vs-branch run: not rerun by the reviewer; nothing under abx/, stealth-check/ or skills/ changed since 29e81b30 (only DECISIONS.md, TELLS.md). Read the raw lines instead: ../r1-verifier/integration.txt:181-182 PASS (download line, exit 0, GETs=1, one 26-byte file, ~/Downloads [] -> []), :891 215 PASS 0 FAIL; ../r1-coder/main-vs-branch.txt main better on no step"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at e04e6fb6 (branch is up to date: merge-base == origin/main 8c9f07af): 764 passed, exit 0 | pass | `r2-review/unit.txt` |
| issue Done-when 1 (unit): test_download.py's 4 cases (click and open print exactly ok / `download: statement.csv (completed)` / url=, exit 0; a plain click prints no download line; ERR_ABORTED without isDownload still exits 1) and test_allowlist.py's 5 cases pass at e04e6fb6 | pass | `r2-review/proof-unit.txt` |
| tests-untouched at e04e6fb6: no first-parent change to abx/tests or stealth-check/t_abx.py after tests commit 54030360, no merge commits, the tests commit removes 0 lines | pass | `r2-review/tests-untouched.txt` |
| issue Done-when 2 (integration checks for click and open of statement.csv) and the main-vs-branch run: not rerun by the reviewer; nothing under abx/, stealth-check/ or skills/ changed since 29e81b30 (only DECISIONS.md, TELLS.md). Read the raw lines instead: ../r1-verifier/integration.txt:181-182 PASS (download line, exit 0, GETs=1, one 26-byte file, ~/Downloads [] -> []), :891 215 PASS 0 FAIL; ../r1-coder/main-vs-branch.txt main better on no step | not-exercised | reviewer is not the integration lane and the code under test is unchanged since the runs at 29e81b30 (git diff --stat 29e81b30..HEAD -- . ':!evidence' = DECISIONS.md, TELLS.md); see ../r1-verifier/integration.txt |
