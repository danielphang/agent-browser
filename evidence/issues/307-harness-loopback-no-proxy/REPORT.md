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
- Docs: a `DECISIONS.md` entry and one line in the harness's docstring. abx, `README.md`, `skills/browser/SKILL.md`,
  `TELLS.md` and the CDP allowlist are unchanged.

## Proof (Done-when)
| claim | evidence |
|---|---|
| On main's harness all 6 new cases fail at the proxy: `URLError` (connection refused) or `HTTPError 403` from `/json/list`, and `ConnectionRefusedError` or `InvalidProxyStatus` from the websocket | `r1-coder/red.txt` |
| On the branch the 6 cases pass. Reverting each part of the fix fails its own cases: the `urlopen` swap fails the two helpers that read `/json/list`, and each `proxy=None` fails its own helper's pair | `r1-coder/unit.txt`, `r1-coder/mutants.txt` |
| Full unit suite: 880 passed | `r1-coder/unit.txt` |
| Integration on lane A2 with the proxy variables on a closed port (8899) and no `no_proxy`, 4 runs: 226, 227, 226 and 226 PASS, 9 not exercised each. Every check that goes through the harness's own loopback calls passes in each run. Each FAIL is a `type` check that #209 tracks | `r1-coder/integration-proxied.txt`, `r1-coder/integration-proxied-repeat1.txt` to `repeat3.txt`, `r1-coder/flake-tally.txt` |
| Integration behind a proxy that answers 403 to every request and logs it: 227 PASS, 0 FAIL, and the proxy logged 0 requests. This covers the cleanup calls whose errors `suppress()` swallows and the readiness wait. The same proxy logs `GET http://127.0.0.1:9350/json/list` and `CONNECT 127.0.0.1:9350` from `urlopen` and `connect` on their default settings | `r1-coder/integration-logged-proxy.txt`, `r1-coder/proxy-control.txt` |

## Unproven or not exercised
- Focus checks in every integration run: the screen was locked (`r1-coder/screen-state.txt`). The diff does not touch
  launch or focus code.
- The main-vs-branch regression run and the ruling on the 30 changed `t_abx.py` lines are the verifier's.
- Two `type` checks failed with the previous command's last keyup inside their key window: the focusable-icon check
  (#164 V1) in 2 of 5 runs and the combobox check (#164 RV1) in 1 of 5. Main fails them the same way, and #209 tracks
  it (nit PREEXISTING-209). The diff does not touch typing.

## Decisions made without you
- The harness gets an opener of its own. A `no_proxy` in `os.environ` would reach every abx command through `ENV`
  and hide abx's own proxy handling, and `urllib.request.install_opener` would change `urlopen` for pytest's whole
  process (`DECISIONS.md`, #307 entry).
- `stealth-check/t_profiles.py`'s readiness wait has the same default and stays out of this PR (proposed as its own
  issue).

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
