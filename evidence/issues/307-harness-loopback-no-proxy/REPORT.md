# #307 report: the integration harness reaches its test Chrome directly, never through a proxy

## What changed
- `stealth-check/t_abx.py` builds one opener with no proxy handler,
  `DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))`. Its 26 `urllib.request.urlopen` calls
  (Chrome's `/json/list`, `/json/close/<id>` and `/json/new`, and the probe server's readiness wait) now call
  `DIRECT.open`. Its 3 websockets `connect` calls (`cdp_main_world_eval`, `thumb_boxes`, `crash_renderer`) pass
  `proxy=None`. abx's own two loopback calls have done the same since #281.
- A script made the swap (`r1-coder/swap.py`). Run on main's `t_abx.py` before the merge with main, it gives the
  branch's file byte for byte (`r1-verifier/swap-check.txt`).
- Tests first, in their own commit (2b79b0a9): `abx/tests/test_it_proxy.py` runs the harness's three CDP helpers
  against a fake Chrome on loopback while `http_proxy` and `https_proxy` name a closed port or a proxy that refuses
  every request, with `no_proxy` unset.
- A source-level case in the same file (commit 807bf57a) reads every call in `t_abx.py`. It fails on a `urlopen`
  call and on a websockets `connect` call without `proxy=None`. The verifier asked for it because the helper cases
  reach three helpers only (finding V1).
- The change that makes a closing tab continue in its opener (#232) merged to main first and added two
  `urllib.request.urlopen` calls to `t_abx.py`. After the branch merged main (1f337dd9), the source-level case failed
  on those two calls (reviewer finding RV1). Commit 24fd4204 makes both call `DIRECT.open`.
- Docs: `DECISIONS.md` entries and one line in the harness's docstring. abx, `README.md`, `skills/browser/SKILL.md`,
  `TELLS.md` and the CDP allowlist are unchanged.

## Proof (Done-when)
| claim | evidence |
|---|---|
| On main's harness all 6 new helper cases fail at the proxy: `URLError` (connection refused) or `HTTPError 403` from `/json/list`, and `ConnectionRefusedError` or `InvalidProxyStatus` from the websocket | `r1-coder/red.txt` |
| On the branch the 6 cases pass. Reverting each part of the fix fails its own cases | `r1-coder/unit.txt`, `r1-coder/mutants.txt` |
| The source-level case fails on main's harness, on the branch merged with main before the swap of #232's calls (lines 820 and 847), and on a one-site `proxy=None` mutant. It passes at the head | `rf1-coder/red.txt`, `rvf1-verifier/rv1-check.txt` |
| Main vs branch behind a proxy that answers 403 to every request: main sends the proxy 50 readiness GETs and a `/json/list`, then stops after 45 checks. The branch passes 227 checks and sends the proxy nothing | `r1-verifier/main-vs-branch.txt` |
| After the merge with main, behind the refusing proxy: the proxy log is empty, and both closing-tab checks, which run the two swapped calls, pass | `rvf1-coder/it-branch-proxied.txt`, `rvf1-coder/it-branch-proxied-proxy-log.txt` |
| The head gets the same results with and without a proxy, apart from the two `type` checks #209 tracks | `rvf1-verifier/proxied-vs-noproxy.txt` |
| Main vs branch at the head, no proxy, same command: the branch fails no check main passes | `rvf1-verifier/main-vs-branch.txt` |
| Full unit suite at the head, which contains `origin/main` ee5afb3d: 910 passed | `gatekeeper/rebased-tests.txt` |

## Unproven or not exercised
- Focus and frontmost checks in every integration run: the screen was locked (`rvf1-verifier/screen-state.txt` and
  each round's `screen-state.txt`). The diff does not touch launch or focus code.
- Two `type` checks (#164 V1 and #164 RV1) failed in some runs with the previous command's last keyup inside their
  key window. Main fails them the same way, and #209 tracks it. The r2 verifier measured the harness's share of the
  gap at 65-89 ms on both sides (`r2-verifier/gap.txt`), and the final main-vs-branch run has the branch failing
  neither (`rvf1-verifier/main-vs-branch.txt`).
- The source-level case catches calls spelled `urlopen` or `connect`. A harness that adds
  `urllib.request.build_opener().open(...)`, `urllib.request.urlretrieve(...)` or a renamed `connect` would pass it
  (`r2-verifier/v1-recheck.txt`). `t_abx.py` has none today. Filed as #389.

## Deferred
- `stealth-check/t_profiles.py`'s readiness wait has the same default proxy settings. It is out of this issue's scope
  (`INTENT.md`) and filed as #388.
- The source-level case's spelling gaps above: filed as #389.
- An optional `chrome_json(path)` helper for the 22 hand-spelled `/json` call sites (reviewer nit RV3,
  `r1-review/verdict.json`): not done and not filed.

## Decisions made without you
- The harness gets an opener of its own. A `no_proxy` in `os.environ` would reach every abx command through `ENV`
  and hide abx's own proxy handling, and `urllib.request.install_opener` would change `urlopen` for pytest's whole
  process (`DECISIONS.md`, #307 entry).
- The verifiers ruled every changed test line accepted: the fix's 30 changed `t_abx.py` lines (r1 verifier) and the
  3 lines that swap #232's calls (rvf1 verifier). The source-level case only adds lines, and the merge's conflict
  resolution touches no test line (`DECISIONS.md`, `r2-review/tests-diff.txt`).
- The r2 reviewer's should-fix finding (R2-1: this report was stale) is fixed by the gatekeeper rewriting this report
  at the head, with no further coder round. The finding was about this file only, and the reviewer found the code
  correct (`r2-review/verdict.json`, `DECISIONS.md`).

## Gates
Gate of every verdict: `gatekeeper/gates.txt`. Full unit suite after `git merge origin/main` (already up to date):
`gatekeeper/rebased-tests.txt`. The r2 review's table below still lists finding R2-1, which this rewrite closes.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-307-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests diff after the tests commit 2b79b0a9 (git diff 2b79b0a9 -- abx/tests stealth-check/t_abx.py): abx/tests untouched; stealth-check/t_abx.py 32 added, 30 removed = 2 added lines (DIRECT, a docstring line) and 30 changed (24 urlopen -> DIRECT.open, 3 connect + proxy=None, 3 continuation lines re-indented)", "focus and frontmost checks of every integration run", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 2b79b0a9 adds abx/tests/test_it_proxy.py alone. At main's harness all 6 cases are red at the proxy: closed proxy -> URLError connection refused from /json/list (cdp_main_world_eval, thumb_boxes) and ConnectionRefusedError from the page websocket (crash_renderer); refusing proxy -> HTTPError 403 from /json/list and InvalidProxyStatus 403 from the websocket | pass | `r1-coder/red.txt` |
| each part of the fix pinned: every DIRECT.open reverted to urlopen -> the 4 cases of the two helpers that read /json/list fail; every proxy=None dropped -> all 6 fail; proxy=None dropped at one connect site at a time -> exactly that helper's 2 cases fail; file restored afterwards | pass | `r1-coder/mutants.txt` |
| the lever: swap.py run on main b99fa780's t_abx.py gives the branch file byte for byte (24 urlopen -> DIRECT.open, 3 connect + proxy=None); no urllib.request.urlopen left in t_abx.py | pass | `r1-coder/swap-check.txt` |
| full unit suite (cd abx && uv run pytest -q) with the fix: 880 passed, exit 0 (main: 874 + the 6 new cases) | pass | `r1-coder/unit.txt` |
| issue proof (Done-when), integration t_abx.py at d53625bb on lane A2 (9350/8871) with http_proxy and https_proxy on a closed port (127.0.0.1:8899) and no no_proxy, 4 runs of the same command (run 1 plus 3 repeats of its FAIL): 226, 227, 226 and 226 PASS, 9 not exercised and 768 INFO each. In every run each check that goes through the harness's own loopback calls passes: the B3 probe control (cdp_main_world_eval), the #346 range checks (thumb_boxes), the #289 crash checks (crash_renderer, page_target), the #350 tabs checks (/json/new, /json/list) and the #106 leave-guard checks (/json/list, /json/close). Each FAIL is #164 V1 or #164 RV1, the flake #209 tracks (finding PREEXISTING-209) | pass | `r1-coder/integration-proxied.txt` |
| issue proof for every loopback call, including the cleanup calls whose errors suppress() swallows and the readiness wait: integration at d53625bb behind a logging proxy that answers 403 to every request (http_proxy and https_proxy on 127.0.0.1:8898, no no_proxy): 227 PASS, 0 FAIL, 9 not exercised, 768 INFO, exit 0, and the proxy logged 0 requests from the harness, abx or Chrome | pass | `r1-coder/integration-logged-proxy.txt` |
| control for the logging proxy: with the same environment, urllib.request.urlopen and websockets connect on their default proxy settings (main's harness code) each reach the proxy, which logs `GET http://127.0.0.1:9350/json/list` and `CONNECT 127.0.0.1:9350` | pass | `r1-coder/proxy-control.txt` |
| tests diff after the tests commit 2b79b0a9 (git diff 2b79b0a9 -- abx/tests stealth-check/t_abx.py): abx/tests untouched; stealth-check/t_abx.py 32 added, 30 removed = 2 added lines (DIRECT, a docstring line) and 30 changed (24 urlopen -> DIRECT.open, 3 connect + proxy=None, 3 continuation lines re-indented) | not-exercised | tests-diff.txt and tests-diff-words.txt show the 30 changed t_abx.py lines; they await the r1 verifier's ruling (the coder may not rule). Reason: DECISIONS.md #307 entry |
| focus and frontmost checks of every integration run | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before each run; each run lists 9 lock NOT-EXERCISED rows. The diff does not touch launch or focus code |
| main-vs-branch regression run | not-exercised | left to the verifier; the coder ran the branch only |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-307-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration runs"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch (cd abx && uv run pytest -q) at 47cbd76e: 880 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| issue proof, unit level: the 6 new cases of abx/tests/test_it_proxy.py fail against origin/main c83809f4's harness (URLError/ConnectionRefusedError behind a closed proxy, HTTPError 403/InvalidProxyStatus behind a refusing one) and pass against the branch's | pass | `r1-verifier/new-tests-main-vs-branch.txt` |
| issue proof, proxy variants the unit tests do not set (uppercase HTTP_PROXY/HTTPS_PROXY, all_proxy, ALL_PROXY=socks5h, no_proxy control) plus page_target: the branch's cdp_main_world_eval, page_target and crash_renderer reach a fake Chrome in all 6 variants; main's fail in the lowercase and uppercase http/https variants | pass | `r1-verifier/env-matrix.txt` |
| issue proof, integration: branch 47cbd76e t_abx.py on lane A2 (9350/8871) behind refusing_proxy.py on 8897 (403 to every request, logs every accepted connection), http_proxy/https_proxy/HTTP_PROXY/HTTPS_PROXY set, no_proxy unset: 227 PASS, 0 FAIL, 9 not exercised, exit 0; the proxy accepted 0 connections | pass | `r1-verifier/it-branch-proxied.txt` |
| main-vs-branch regression run, same command and proxy: origin/main c83809f4 sends the proxy 50 readiness GETs and GET /json/list, then stops with HTTPError 403 at run_checks 9a after 45 checks (exit 1, no SUMMARY); the 45 checks both runs reported have the same status; the branch fails no check | pass | `r1-verifier/main-vs-branch.txt` |
| tests-untouched diff after tests commit 2b79b0a9: abx/tests untouched; t_abx.py 30 changed lines, each equal to an added line modulo urlopen->DIRECT.open, proxy=None and whitespace, plus 2 added; ruled accepted in DECISIONS.md by this verifier | pass | `r1-verifier/tests-diff.txt` |
| focus and frontmost checks of the integration runs | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before both runs; it-branch-proxied.txt lists 9 NOT-EXERCISED lock rows. The diff touches no launch or focus code |

Findings:
- **V1** (should-fix) Nothing stops a new t_abx.py loopback call from going through the proxy again. The unit test pins only the three helpers it calls, and the 24 swapped call sites carry no check of their own. Open PR #232 (issue/146-closed-tab-opener) adds two `urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list"...)` calls; its t_abx.py merges with this branch without a conflict, so after both land the harness sends those to the proxy and the #307 Done-when fails again with every unit test green. — reintroduction-232.txt

### rf1-coder — coder (fix wave rf1, after r1 verifier) round 2

gate: `{"gate": "pass", "stage": "issue-307-code", "round": 2, "role": "coder (fix wave rf1, after r1 verifier)", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py, lane A2)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| finding V1 reproduced, then fixed: new case test_no_harness_call_takes_the_default_proxy (commit 807bf57a) reads every call in stealth-check/t_abx.py with ast and fails on a urlopen call or a connect call without proxy=None. It passes on the branch's t_abx.py; it fails on origin/main c83809f4's (24 urlopen lines and the 3 connect lines), on the merge of this branch with open PR #232's head 4abde457 (its 2 urlopen calls, merged lines 820 and 847, the lines reintroduction-232.txt names), and on a mutant that drops proxy=None from crash_renderer's connect only (line 1092); t_abx.py restored afterwards | pass | `rf1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) at 807bf57a: 881 passed, exit 0 (880 before this wave + the new case) | pass | `rf1-coder/unit.txt` |
| tests diff of this fix wave (git diff 90194f5d HEAD -- abx/tests stealth-check/t_abx.py): 12 lines added to abx/tests/test_it_proxy.py (one import and the new case), 0 removed or changed, t_abx.py untouched, no merge commits on the branch; added-only lines need no ruling | pass | `rf1-coder/tests-diff.txt` |
| integration run (stealth-check/t_abx.py, lane A2) | not-exercised | not run this wave: the wave adds one unit case and changes no code the run executes. harness-unchanged.txt shows stealth-check/, abx/abx, skills/, TELLS.md and the allowlist test unchanged since d53625bb, and t_abx.py is blob 78f4bb98 at d53625bb and at HEAD, the file the r1 verifier's proxied run used (r1-verifier/it-branch-proxied.txt). screen-state.txt saved for the record |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-307-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration runs"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at f6b06369 (cd abx && uv run pytest -q): 881 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| finding V1 re-check, through the committed case test_no_harness_call_takes_the_default_proxy run unmodified against t_abx.py versions in a scratch folder (worktree untouched): passes on HEAD and on HEAD merged with origin/main c83809f4 (clean); fails on origin/main (24 urlopen, 3 connect), on HEAD merged with PR #232's current head cc66beac (its 2 urlopen at merged lines 820 and 847; only DECISIONS.md conflicts), and on three mutants (connect without proxy=None, proxy=True, one added urlopen) | pass | `r2-verifier/v1-recheck.txt` |
| issue proof, integration: f6b06369's t_abx.py on lane A2 behind refusing_proxy.py on 8897 (403 to everything, logs every connection), http_proxy/https_proxy/HTTP_PROXY/HTTPS_PROXY set, no_proxy unset, 4 full runs: the proxy accepted 0 connections in each; 227 PASS in 1 run, 226 PASS + 1 FAIL in 3; each FAIL is #164 V1 with the previous type's stray keyup, the pre-existing #209 flake (finding R2-1), 2 of 3 repeats failing it so it is a finding, not a flake | pass | `r2-verifier/fail-tally.txt` |
| main-vs-branch regression run, same command and proxy: origin/main c83809f4 sends the proxy 50 readiness GETs and GET /json/list and stops with HTTPError 403 at 9a after 45 checks; the branch reports 227 checks and sends nothing. On the 45 shared checks the one difference is #164 V1 (#209 flake). 12 main runs and 11 branch runs of the #164 checks, 6 of them interleaved pairs, show main failing them too (4 of 12 runs) and the failing condition measured: gap from the previous keyup to the next t0 under 300 ms, 44 of 44; the harness part of that gap is 65-89 ms on both sides, the rest is abx's own run, which the diff does not change | pass | `r2-verifier/main-vs-branch.txt` |
| tests-untouched diff of the fix wave (git diff 90194f5d HEAD -- abx/tests stealth-check/t_abx.py): 10 non-blank lines (12 with blanks) added to abx/tests/test_it_proxy.py, 0 removed or changed, t_abx.py blob 78f4bb98 unchanged since the r1 ruling, no merge commits; added-only, no ruling needed | pass | `r2-verifier/tests-diff.txt` |
| focus and frontmost checks of the integration runs | not-exercised | screen locked: screen-state.txt and ab-pairs.txt show com.apple.loginwindow before every run; each full run lists 9 NOT-EXERCISED lock rows. The diff touches no launch or focus code |

### r1-review — code reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-307-review", "round": 1, "role": "code reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD af8334b4 (cd abx && uv run pytest -q): 881 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched diff after tests commit 2b79b0a9: abx/tests only adds lines (12, 0 removed); t_abx.py has no change since d53625bb, whose 30 changed lines the r1 verifier ruled accepted in DECISIONS.md:3612; no merge commits on the branch | pass | `r1-review/tests-diff.txt` |

Findings:
- **RV1** (should-fix) origin/main now holds PR #232 (ee5afb3d), whose two new `urllib.request.urlopen(...json/list...)` calls merge into t_abx.py without a conflict. On the branch merged with current main, those two calls go through the proxy again, and the branch's own test_no_harness_call_takes_the_default_proxy fails (`assert ([820, 847], []) == ([], [])`), so the full suite after the merge is 1 failed, 909 passed. Merge rule (3) cannot hold until this is fixed. DECISIONS.md also conflicts (both sides append). The r2 verifier's 'passes on HEAD merged with origin/main' was true at c83809f4, before #232 landed. — merge-main.txt

### rvf1-coder — coder (review fix wave rvf1, after r1 review) round 3

gate: `{"gate": "pass", "stage": "issue-307-code", "round": 3, "role": "coder (review fix wave rvf1, after r1 review)", "failed_checks": [], "not_exercised": ["tests-untouched diff after the merge: the branch's own commits since tests commit 2b79b0a9 (git log -p --first-parent --no-merges) plus git show --remerge-diff 1f337dd9. The merge's resolution touches only DECISIONS.md, no test line. Fix commit 24fd4204 changes 3 lines of stealth-check/t_abx.py (two DIRECT.open calls and one re-indented continuation line)", "focus and frontmost checks of the integration run", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| finding RV1 reproduced on the branch, then fixed: after `git merge origin/main` (merge 1f337dd9, main ee5afb3d), test_no_harness_call_takes_the_default_proxy fails on the merge's t_abx.py with `assert ([820, 847], []) == ([], [])` (#232's two urlopen calls in check_self_close) and passes on HEAD 24fd4204, where both call DIRECT.open; r1-coder/swap.py run on origin/main's t_abx.py gives HEAD's file apart from the indent of line 821, a continuation line swap.py has no pattern for | pass | `rvf1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) at 24fd4204, the branch merged with origin/main ee5afb3d: 910 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| issue proof after the merge, integration run of HEAD 24fd4204's t_abx.py on lane A2 (9350/8871) behind r2-verifier/refusing_proxy.py on 8897, http_proxy/https_proxy/HTTP_PROXY/HTTPS_PROXY set, no_proxy unset: the proxy log has 0 lines; ALL_CHECKS[231] and [232] (check_self_close, which runs the two swapped calls) PASS; SUMMARY 228 PASS, 2 FAIL, 11 not exercised. The 2 FAILs are #164 V1 and #164 RV1 with the previous type's stray keyup ('u', 'e', 'latefield') and ('u', 'e', 'latefield2'), the pre-existing #209 case the r2 verifier measured on main and on the branch (r2-verifier/flake-tally.txt, finding R2-1); this wave changes no line those checks run | pass | `rvf1-coder/it-branch-proxied.txt` |
| tests-untouched diff after the merge: the branch's own commits since tests commit 2b79b0a9 (git log -p --first-parent --no-merges) plus git show --remerge-diff 1f337dd9. The merge's resolution touches only DECISIONS.md, no test line. Fix commit 24fd4204 changes 3 lines of stealth-check/t_abx.py (two DIRECT.open calls and one re-indented continuation line) | not-exercised | ruling pending: the 3 changed t_abx.py lines in 24fd4204 (tests-diff.txt, lines 3-28) need the next verifier's ruling, recorded as requested in DECISIONS.md under '#307 fix wave 1 after review'; a coder does not rule its own test-file change |
| focus and frontmost checks of the integration run | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before the run; it-branch-proxied.txt reports those checks NOT-EXERCISED (screen locked) |
| main-vs-branch regression run | not-exercised | not run by the coder; the r2 verifier's run (r2-verifier/main-vs-branch.txt) predates the merge, and the next verifier's regression run covers this wave |

### rvf1-verifier — verifier (re-check after review fix wave rvf1) round 4

gate: `{"gate": "pass", "stage": "issue-307-verify", "round": 4, "role": "verifier (re-check after review fix wave rvf1)", "failed_checks": [], "not_exercised": ["focus and frontmost checks of both integration runs"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| finding RV1 re-checked: HEAD d8ff1dc8 contains origin/main ee5afb3d (merge 1f337dd9, a plain merge). HEAD's t_abx.py has no urlopen( call; its 3 connect( calls pass proxy=None; #232's two /json/list calls in check_self_close (lines 820, 847) call DIRECT.open. test_no_harness_call_takes_the_default_proxy, run in a scratch tree with the merge commit's t_abx.py, fails with `assert ([820, 847], []) == ([], [])`; with HEAD's t_abx.py it passes. DECISIONS.md at HEAD holds every line of origin/main's file (3802) and of the branch's pre-merge file (3624), each in order, and no conflict marker. The PR body's Tradeoffs line now says #232 merged first and names the 3 swapped lines | pass | `rvf1-verifier/rv1-check.txt` |
| full unit suite at HEAD d8ff1dc8, merged with origin/main ee5afb3d (cd abx && uv run pytest -q): 910 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched diff after the merge: git log -p --first-parent --no-merges 2b79b0a9..HEAD -- abx/tests stealth-check/t_abx.py gives d53625bb (30 changed lines, ruled accepted by the r1 verifier), 807bf57a (12 added lines only) and 24fd4204 (3 changed lines); git show --remerge-diff 1f337dd9 on the test paths is empty. Each of 24fd4204's 3 removed lines equals its added line once urllib.request.urlopen( reads DIRECT.open( and whitespace is ignored (tests-diff-pairing.txt). This verifier ruled the 3 lines accepted in DECISIONS.md ('Ruling: the #307 review fix wave's 3 changed lines') | pass | `rvf1-verifier/tests-diff.txt` |
| issue proof after the merge: the head's harness gets the same results with and without a proxy. it-branch-noproxy.txt (no proxy variables, lane A2) is 230 PASS, 0 FAIL, 11 not exercised; rvf1-coder/it-branch-proxied.txt (refusing proxy, 0 lines in its log) is 228 PASS, 2 FAIL, 11 not exercised. Of 234 checks in both runs, 2 differ: #164 V1 and #164 RV1, the stray-keyup type case the r2 verifier measured as the pre-existing #209 flake on main and on the branch (r2-verifier/flake-tally.txt). Both #146 closing-tab checks, which run the two swapped calls, pass in both runs | pass | `rvf1-verifier/proxied-vs-noproxy.txt` |
| main-vs-branch regression run, same command, no proxy, lane A2, one after the other: origin/main ee5afb3d 229 PASS, 1 FAIL (#164 V1, the #209 flake), 11 not exercised; branch d8ff1dc8 230 PASS, 0 FAIL, 11 not exercised. 234 checks in both, none only in one run; checks where the branch fails more often than main: 0. The 1-check gap is main's #209 flake, not an effect of this PR (load 3.16 before the branch run, 5.56 before main's) | pass | `rvf1-verifier/main-vs-branch.txt` |
| focus and frontmost checks of both integration runs | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before both runs; it-branch-noproxy.txt and it-main-noproxy.txt report those checks NOT-EXERCISED (screen locked) |

### r2-review — code reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-307-review", "round": 2, "role": "code reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD e909660d, which contains origin/main ee5afb3d (merge-base equals origin/main, head.txt) (cd abx && uv run pytest -q): 910 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched diff after tests commit 2b79b0a9: branch commits d53625bb (t_abx.py, 30 changed + 2 added, ruled accepted in DECISIONS.md by the r1 verifier), 807bf57a (abx/tests, 12 added, 0 removed), 24fd4204 (t_abx.py, 3 changed, ruled accepted in DECISIONS.md by the rvf1 verifier); git show --remerge-diff 1f337dd9 on the test paths is empty. No unruled test change | pass | `r2-review/tests-diff.txt` |

Findings:
- **R2-1** (should-fix) REPORT.md was last written at f6b06369 and now states things that are no longer true at the head. Lines 16-18 call #232 'another open PR' whose calls 'the case fails on'; #232 merged as ee5afb3d, the branch merged it in 1f337dd9 and swapped its two calls in 24fd4204, and the report says none of this. Line 30 gives 881 passed; the head gives 910. Line 37 says the integration run was not repeated after the source-level case; the r2 verifier ran it 4 more times and the rvf1 coder and verifier ran it again after the merge. The Gates section has blocks for r1-coder, r1-verifier and rf1-coder only; r2-verifier, r1-review, rvf1-coder and rvf1-verifier are missing, so the main-vs-branch run at the final head (rvf1-verifier/main-vs-branch.txt) and the rvf1 ruling are not in the report the PR links. This is the r1 review's nit RV2, not fixed and grown since. The PR body links REPORT.md at f6b06369, so a reader of the PR gets the stale version. — report-stale.txt
