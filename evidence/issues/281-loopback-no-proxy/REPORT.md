# #281 report: abx reaches its own Chrome directly, never through a proxy

## What changed
- `chrome.ws_url` (`abx/abx/chrome.py`) probes `127.0.0.1:<port>/json/version` through
  `urllib.request.build_opener(urllib.request.ProxyHandler({}))` instead of `urlopen`. `urlopen` used the proxy
  named by `http_proxy`/`https_proxy` or by macOS.
- `CDP.connect` (`abx/abx/cdp.py`) passes `proxy=None` to websockets' `connect`. Its default, `proxy=True`, sent
  `CONNECT 127.0.0.1:<port>` to the configured proxy.
- `abx/pyproject.toml` requires `websockets>=15`, the first release whose `connect` takes `proxy=`. `uv.lock` already
  pinned 17.4, so only its specifier line changed.
- Docs: `README.md`, `DESIGN-abx.md`, `DECISIONS.md`. `skills/browser/SKILL.md` is unchanged: an agent still stops
  on the same error lines, which no longer appear falsely. No CDP method, flag, allowlist or tell change.
- Tests first: `0aad8021` adds four cases to `abx/tests/test_launch.py` (closed and refusing proxy, for `ensure` and
  for `CDP.connect`) against a fake Chrome that serves `/json/version` and a CDP websocket on one loopback port.

## Proof (Done-when)
| claim | evidence |
|---|---|
| With `http_proxy`/`https_proxy` on a closed local port, `ensure` returns the websocket URL with no launch and the websocket connects; on main the same test launches Chrome | `r1-verifier/red-on-main.txt`, `r1-verifier/websockets-floor.txt`, `r1-coder/red.txt`, `r1-coder/green.txt` |
| Each call site is pinned by its own pair of tests (revert one file, its two cases fail), reproduced by the coder and independently by the reviewer | `r1-coder/mutants.txt`, `r1-review/mutants.txt` |
| Main vs branch over 12 proxy env variants: the branch is ok in 12 of 12 with 0 requests to the proxy and 0 launches; main fails 10 of 12 (false port-in-use, stray launch plus 15 s timeout, raw proxy errors) | `r1-verifier/env-matrix-branch.txt`, `r1-verifier/env-matrix-main.txt` |
| The issue's own repro (`abx snapshot` via `cli.main`, incl. a simulated macOS system proxy): main fails 3 modes, the branch prints ok in all 5 | `r1-coder/proof-main.txt`, `r1-coder/proof-branch.txt`, `r1-verifier/proof-rerun.txt` |
| Real throwaway Chrome behind a live refusing proxy: the branch opens, snapshots, clicks and goes back with 0 proxy log lines and no probe tell; main's abx calls that healthy Chrome "another program" | `r1-verifier/real-chrome-403.txt`, `r1-coder/real-chrome.txt` |
| Unit suite 707 passed after `git merge origin/main` (already up to date, base `a30e58b1`), on macOS | `r1-gatekeeper/rebased-tests.txt` |
| Integration 186 PASS, 0 FAIL at the code the PR merges | `r1-verifier/integration.txt` |
| No test line changed after the tests commit; the one import line the tests commit widened is ruled in `DECISIONS.md` | `r1-gatekeeper/tests-diff.txt`, `r1-verifier/tests-diff.txt` |

Gates: coder, verifier and reviewer all `pass`, 0 blocking, 0 should-fix (`r1-gatekeeper/gates.txt`). The
gatekeeper opened the raw files the last verifier and reviewer verdicts cite and found they say what is claimed
(`r1-gatekeeper/spot-check.txt`). Commits after the reviewer's head touch only its own evidence, so the reviewer read
the final code diff.

## Unproven or not exercised
- Focus checks in every integration run: the screen was locked (`r1-coder/screen-state.txt`,
  `r1-verifier/screen-state.txt`). The diff does not touch `launch()`, `restore_front` or the focus flow, but it does
  change `ws_url`, the probe whose answer decides whether `ensure` launches Chrome. Treat this PR as touching the
  launch path in the unlocked-run tracker.
- A real macOS system web proxy was not configured (that would change the machine's settings). That path was simulated
  by patching urllib's sysconf lookups, which both urllib and websockets read through `getproxies()`. The fix never
  calls them.
- CI did not run (account billing; main has the same).

## Deferred
- #307: `stealth-check/t_abx.py` reaches its own test Chrome and probe server through the environment's proxy
  (r1-coder C4, r1-verifier V1). Out of scope; a test-file change that needs its own ruling.
- Nits not taken, recorded here only: R1 (reword the `ws_url` docstring sentence so it says a proxy *would otherwise*
  answer) and V2 (parametrize the proxy fixture over uppercase, https-only and `ws_proxy` names; the branch already
  passes those in `r1-verifier/env-matrix-branch.txt`).

## Decisions made without you
- Raised the websockets floor to 15 rather than guard the `proxy=` argument by version (`DECISIONS.md`, #281 entry).
- Turned the proxy off at the two call sites rather than set `no_proxy` in `os.environ`, which every child process
  would inherit (`DECISIONS.md`).
- Merged with two nits open (R1, V2) and no fix wave: the merge rule sends only should-fix findings to a fix wave.
- Filed one issue (#307) for the two duplicate harness-proxy proposals (coder C4, verifier V1).

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-281-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 0aad8021 adds the #281 tests to abx/tests/test_launch.py alone. At main's code all 4 are red for the issue's reasons, alone and inside the whole file: closed proxy -> `ensure` launches Chrome while one answers; refusing proxy -> `port N is in use by another program`; websocket with closed proxy -> ConnectionRefusedError at the proxy's port; refusing proxy -> InvalidProxyStatus | pass | `r1-coder/red.txt` |
| the same 4 tests green at fix commit 566143ef, alone and inside the whole file (17 passed) | pass | `r1-coder/green.txt` |
| each call site pinned: chrome.py alone reverted to main -> the 2 ensure cases fail; cdp.py alone reverted -> the 2 websocket cases fail | pass | `r1-coder/mutants.txt` |
| full unit suite (cd abx && uv run pytest -q) at 566143ef: 707 passed, exit 0 | pass | `r1-coder/unit.txt` |
| issue proof, main vs branch (issue's own repro: cli.main snapshot against a fake Chrome, `open` faked, one process per mode). Main a30e58b1: 403 env proxy -> `error: port N is in use by another program`, proxy saw GET /json/version; closed env proxy -> launch + `nothing answered within 15 s` after 15.1 s; simulated macOS system proxy -> port-in-use error; no_proxy=127.0.0.1 -> ok | pass | `r1-coder/proof-main.txt` |
| issue proof, branch 566143ef: all five modes (none, 403, down, system, no_proxy) print ok, exit 0 in 0.1 s, proxy saw nothing, no Chrome launch. Branch better than main on 3 modes, equal on 2, worse on none | pass | `r1-coder/proof-branch.txt` |
| real throwaway Chrome (port 9347, profile in scratchpad, local probe page from stealth-check/www), http_proxy/https_proxy on a closed port: branch `abx open` launches Chrome and loads the page (ok, 4.0 s), `abx snapshot` ok; main's abx against that same healthy Chrome: `error: Chrome pid 98724 already runs profile ... but does not answer on port 9347; quit it and retry`; branch again ok; 0 processes left after cleanup | pass | `r1-coder/real-chrome.txt` |
| websockets floor: asyncio connect() takes proxy= from 15.0 (13.1, 14.2: no); pyproject now websockets>=15, uv.lock keeps 17.4 (specifier line only) | pass | `r1-coder/websockets-proxy-arg.txt` |
| tests-untouched diff: git diff 0aad8021 -- abx/tests stealth-check/t_abx.py at 566143ef is empty; nothing to rule | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py (lane A) at 566143ef, screen locked: 186 PASS, 0 FAIL, 5 not exercised (focus), exit 0; launch and exact-flags checks PASS | pass | `r1-coder/integration.txt` |
| focus checks (front restored after launch, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines 5, 199, 204-206. The diff does not touch launch or focus code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-281-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks in the integration run (front restored after launch, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 4f1fc982 (cd abx && uv run pytest -q): 707 passed, exit 0; 707 = main's 703 + the 4 new #281 cases | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 4f1fc982 (screen locked): 186 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `r1-verifier/integration.txt` |
| focus checks in the integration run (front restored after launch, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the run; integration.txt lines 5, 199, 204-206. The diff touches no launch or focus code |
| tests-untouched diff: git log -p --first-parent --no-merges 0aad8021..HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits; the one changed line vs main (import widened to cdp) is inside the tests commit and is ruled in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof, red half: the branch's tests on main's abx/abx (scratch copy, code diff-identical to origin/main) fail all 4 #281 cases for the issue's reasons, alone and in the whole file: [closed] ensure launches Chrome while one answers (the Done-when's 'on main the same test launches'), [refusing] port-in-use, websocket ConnectionRefused at the proxy port / InvalidProxyStatus | pass | `r1-verifier/red-on-main.txt` |
| issue proof, green half: the same 4 cases pass at HEAD (closed-port proxy: ensure returns the websocket URL with no launch, the websocket connects and answers Target.getTargets), also with websockets pinned to the new floor 15.0; uv lock --check clean | pass | `r1-verifier/websockets-floor.txt` |
| main-vs-branch regression, verifier's own repro (abx snapshot via cli.main, fake Chrome serving /json/version and the websocket on one port, open faked) over 6 env variants (lower, UPPER, http only, https only, ws_proxy only, all_proxy socks5h) x {refusing, closed} proxy: branch ok in 12/12, proxy saw 0 requests, 0 launches; main (next check) fails 10/12 (port-in-use x3, stray launch + 15 s timeout x3, raw InvalidProxyStatus x2, ConnectionRefused x2) and is ok only for all_proxy (neither urllib nor websockets reads it). Branch worse than main in 0 cases | pass | `r1-verifier/env-matrix-branch.txt` |
| main-vs-branch regression, the same env matrix on origin/main a30e58b1 (the baseline the branch is compared with): 10/12 fail, ok only for all_proxy; recorded for the comparison | pass | `r1-verifier/env-matrix-main.txt` |
| main-vs-branch regression, coder's proof.sh re-run by the verifier incl. the simulated macOS system proxy: main fails 403 / down / system, branch ok in all 5 modes | pass | `r1-verifier/proof-rerun.txt` |
| real throwaway Chrome (port 9348, scratch profile, stealth-check/www pages) under a LIVE refusing proxy in http_proxy/https_proxy: branch open/snapshot/text/click (new tab)/back all ok, proxy log 0 lines, probe reads webdriver=false cdpEver=false untrustedInput=false; main's abx against the same healthy Chrome: `error: port 9348 is in use by another program (pid P: .../Google Chrome ...)` and the proxy logged GET /json/version; branch again ok; 0 Chrome processes left | pass | `r1-verifier/real-chrome-403.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-281-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py at HEAD (reviewer did not rerun; HEAD e2a5cb5f differs from the verifier's 4f1fc982 only in evidence files and the DECISIONS.md test-change ruling (no code), and the verifier's run there was 186 PASS, 0 FAIL in ../r1-verifier/integration.txt)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD e2a5cb5f (cd abx && uv run pytest -q): 707 passed; branch is level with origin/main a30e58b1 (merge-base = origin/main), so this is also the after-merge run | pass | `r1-review/unit.txt` |
| issue's proof, reviewer's own run: the 4 #281 cases in a scratch copy of HEAD's abx; pass as is; chrome.py alone reverted to origin/main -> the 2 ensure cases fail (launch while Chrome answers; port-in-use); cdp.py alone reverted -> the 2 websocket cases fail (ConnectionRefused at the proxy port; InvalidProxyStatus); both reverted (code identical to origin/main) -> 4 failed. The closed-proxy ensure case launches on main, as the Done-when asks | pass | `r1-review/mutants.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges 0aad8021..HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits; the one changed line vs main (import widened to cdp) is inside the tests commit and ruled in DECISIONS.md (#281 ruling entry) | pass | `r1-review/diff-checks.txt` |
| no CDP method string added in abx/abx (allowlist unaffected) | pass | `r1-review/diff-checks.txt` |
| integration t_abx.py at HEAD (reviewer did not rerun; HEAD e2a5cb5f differs from the verifier's 4f1fc982 only in evidence files and the DECISIONS.md test-change ruling (no code), and the verifier's run there was 186 PASS, 0 FAIL in ../r1-verifier/integration.txt) | not-exercised | reviewer role; one integration lane at a time; screen locked (screen-state.txt: com.apple.loginwindow). Verifier's run: ../r1-verifier/integration.txt |
