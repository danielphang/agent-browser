# #307 report: the integration harness reaches its test Chrome directly, never through a proxy

## What changed
- `stealth-check/t_abx.py` builds one opener with no proxy handler,
  `DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))`. Its 24 `urllib.request.urlopen` calls
  (Chrome's `/json/list`, `/json/close/<id>` and `/json/new`, and the probe server's readiness wait) now call
  `DIRECT.open`. Its 3 websockets `connect` calls (`cdp_main_world_eval`, `thumb_boxes`, `crash_renderer`) pass
  `proxy=None`. abx's own two loopback calls have done the same since #281.
- A script made the swap (`r1-coder/swap.py`). Run on main's `t_abx.py`, it gives the branch's file byte for byte
  (`r1-coder/swap-check.txt`).
- Tests first, in their own commit (2b79b0a9): `abx/tests/test_it_proxy.py` runs the harness's three CDP helpers
  against a fake Chrome on loopback while `http_proxy` and `https_proxy` name a closed port or a proxy that refuses
  every request, with `no_proxy` unset.
- A source-level case in the same file reads every call in `t_abx.py`. It fails on a `urlopen` call and on a
  websockets `connect` call without `proxy=None` (commit 807bf57a). The verifier asked for it because the helper
  cases reach three helpers only (finding V1). Another open PR, which makes a closing tab continue in its opener
  (#232), adds two `urllib.request.urlopen` calls to `t_abx.py`. They merge with this branch without a conflict, and
  the case fails on that merge.
- Docs: a `DECISIONS.md` entry and one line in the harness's docstring. abx, `README.md`, `skills/browser/SKILL.md`,
  `TELLS.md` and the CDP allowlist are unchanged.

## Proof (Done-when)
| claim | evidence |
|---|---|
| On main's harness all 6 new cases fail at the proxy: `URLError` (connection refused) or `HTTPError 403` from `/json/list`, and `ConnectionRefusedError` or `InvalidProxyStatus` from the websocket | `r1-coder/red.txt` |
| On the branch the 6 cases pass. Reverting each part of the fix fails its own cases: the `urlopen` swap fails the two helpers that read `/json/list`, and each `proxy=None` fails its own helper's pair | `r1-coder/unit.txt`, `r1-coder/mutants.txt` |
| Full unit suite before the source-level case: 880 passed | `r1-coder/unit.txt` |
| Integration on lane A2 with the proxy variables on a closed port (8899) and no `no_proxy`, 4 runs: 226, 227, 226 and 226 PASS, 9 not exercised each. Every check that goes through the harness's own loopback calls passes in each run. Each FAIL is a `type` check that #209 tracks | `r1-coder/integration-proxied.txt`, `r1-coder/integration-proxied-repeat1.txt` to `repeat3.txt`, `r1-coder/flake-tally.txt` |
| The source-level case passes on the branch's `t_abx.py`. It fails on main's (24 `urlopen` lines, 3 `connect` lines), on this branch merged with the open closing-tab PR (#232; its 2 `urlopen` lines), and on a mutant that drops `proxy=None` from one `connect` | `rf1-coder/red.txt` |
| Full unit suite with the source-level case: 881 passed | `rf1-coder/unit.txt` |
| Main-vs-branch, same command behind a proxy that answers 403 to every request: main sends the proxy 50 readiness GETs and a `/json/list`, then stops after 45 checks; the branch passes 227 checks with 0 FAIL, and the proxy accepts no connection | `r1-verifier/main-vs-branch.txt`, `r1-verifier/it-branch-proxied.txt` |
| Integration behind a proxy that answers 403 to every request and logs it: 227 PASS, 0 FAIL, and the proxy logged 0 requests. This covers the cleanup calls whose errors `suppress()` swallows and the readiness wait. The same proxy logs `GET http://127.0.0.1:9350/json/list` and `CONNECT 127.0.0.1:9350` from `urlopen` and `connect` on their default settings | `r1-coder/integration-logged-proxy.txt`, `r1-coder/proxy-control.txt` |

## Unproven or not exercised
- Focus checks in every integration run: the screen was locked (`r1-coder/screen-state.txt`). The diff does not touch
  launch or focus code.
- The integration run was not repeated after the source-level case. The case changes no code the run executes, and
  `t_abx.py` is the file the verifier ran (`rf1-coder/harness-unchanged.txt`).
- Two `type` checks failed with the previous command's last keyup inside their key window: the focusable-icon check
  (#164 V1) in 2 of 5 runs and the combobox check (#164 RV1) in 1 of 5. Main fails them the same way, and #209 tracks
  it (nit PREEXISTING-209). The diff does not touch typing.

## Decisions made without you
- The harness gets an opener of its own. A `no_proxy` in `os.environ` would reach every abx command through `ENV`
  and hide abx's own proxy handling, and `urllib.request.install_opener` would change `urlopen` for pytest's whole
  process (`DECISIONS.md`, #307 entry).
- `stealth-check/t_profiles.py`'s readiness wait has the same default and stays out of this PR (proposed as its own
  issue).
- The verifier ruled the 30 changed `t_abx.py` lines accepted (`DECISIONS.md`, round r1). The source-level case adds
  12 lines to `abx/tests/test_it_proxy.py` and changes none, so it needs no ruling (`rf1-coder/tests-diff.txt`).

## Gates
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
