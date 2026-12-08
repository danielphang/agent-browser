# #281 report: abx reaches its own Chrome directly, never through a proxy

## What changed
- `chrome.ws_url` (`abx/abx/chrome.py`) probes `127.0.0.1:<port>/json/version` through
  `urllib.request.build_opener(urllib.request.ProxyHandler({}))` instead of `urlopen`, which used the proxy named
  by `http_proxy`/`https_proxy` or by macOS.
- `CDP.connect` (`abx/abx/cdp.py`) passes `proxy=None` to websockets' `connect`. Its default, `proxy=True`, sent
  `CONNECT 127.0.0.1:<port>` to the configured proxy.
- `abx/pyproject.toml` requires `websockets>=15`, the first release whose `connect` takes `proxy=`. `uv.lock` already
  pinned 17.4, so only its specifier line changed.
- Docs: `README.md` (no `no_proxy` entry needed), `DESIGN-abx.md` (dependency floor; the probe and websocket go
  direct), `DECISIONS.md`. `skills/browser/SKILL.md` is unchanged: an agent still stops on the same error lines, which
  no longer appear falsely. No CDP method, flag, allowlist or tell change.
- Tests first: `0aad8021` adds four cases to `abx/tests/test_launch.py` (closed and refusing proxy × `ensure` and
  `CDP.connect`) against a fake Chrome that serves `/json/version` and a CDP websocket on one loopback port.

## Proof
| claim | evidence |
|---|---|
| The four new tests are red on main for the issue's reasons (a launch while Chrome answers; `port N is in use by another program`; the websocket refused at the proxy's port; `InvalidProxyStatus`), alone and inside the whole file | `r1-coder/red.txt` |
| The same tests pass at the fix, and each call site is pinned by its own pair (revert one file, its two cases fail) | `r1-coder/green.txt`, `r1-coder/mutants.txt` |
| The issue's repro (`abx snapshot` via `cli.main`, fake Chrome, `open` faked): main fails with a 403 proxy (blames another program), a closed proxy (launches, fails after 15.1 s) and a simulated macOS system proxy. The branch prints `ok` in every mode, launches nothing and sends nothing to the proxy | `r1-coder/proof-main.txt`, `r1-coder/proof-branch.txt` |
| Real throwaway Chrome, proxy env on a closed port: the branch launches it, opens the local probe page and snapshots. Main's abx, against that same healthy Chrome, says `Chrome pid P already runs profile … quit it and retry` | `r1-coder/real-chrome.txt` |
| Full unit suite 707 passed. Integration 186 PASS, 0 FAIL | `r1-coder/unit.txt`, `r1-coder/integration.txt` |

## Unproven or not exercised
- Focus checks in the integration run: the screen was locked (`r1-coder/screen-state.txt`). The diff touches no launch
  or focus code.
- A real macOS system web proxy was not configured (that would change the machine's settings). That path was simulated
  by patching urllib's sysconf lookups, which both urllib and websockets read through `getproxies()`. The fix never
  calls them.

## Decisions made without you
- Raised the websockets floor to 15 rather than guard the `proxy=` argument by version (`DECISIONS.md`, #281 entry).
- Turned the proxy off at the two call sites rather than set `no_proxy` in `os.environ`, which every child process
  would inherit (`DECISIONS.md`).
- Left `stealth-check/t_abx.py`'s own `/json` calls (which also honour a proxy) out of scope. Proposed as a separate issue.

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
