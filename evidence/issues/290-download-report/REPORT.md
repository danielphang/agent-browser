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
- Unit: `r1-coder/proof-unit.txt`. The tests were red on main for the two download cases (`r1-coder/red.txt`).
- Integration checks 214 and 215 (`r1-coder/integration.txt`, run 2 at 29e81b30): `click` and `open` each print
  `download: statement.csv (completed)`, exit 0, cause one GET, and save exactly one 26-byte file in the run's download
  folder. `~/Downloads` gains no file.
- Main vs branch on 9 steps (`r1-coder/main-vs-branch.txt`): main does better on no step.

**Unproven or not exercised.**
- Focus checks: the screen was locked during both runs. The diff touches no launch or focus code.
- Not measured: what Chrome sends for a download it holds for the user to keep (a file Safe Browsing flags).
- A download that a page starts in a new tab is saved with a plain `ok`, as on main (`main-vs-branch.txt` S3). SKILL.md
  covers this case, and it is proposed as a follow-up.

**Decisions made without you** (DECISIONS.md, "#290"):
- `open` reads `isDownload` instead of matching ERR_ABORTED to any download event.
- Downloads are recorded by a handler, because 33 existing unit-test fakes have no `CDP.events`.
- An act waits up to 15 s for a download to finish.
- abx reads the Page download events, which Chrome 158 marks deprecated. The Browser ones would need
  `Browser.setDownloadBehavior`, a command abx never sends. If Chrome stops sending the Page events, a download is
  reported as a plain `ok` and `t_abx.py` checks 214/215 fail (`rvf1-coder/repro/protocol_download.txt`).
- The harness writes the throwaway profile's Preferences, so downloads go to the run dir.
- After integration run 1, `server.py` sends the `.csv` fixture `no-store`. Chrome had served the second fetch from its
  cache (`r1-coder/repro/spike_cache.txt`). The check lines are unchanged.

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
