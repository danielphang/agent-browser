# #281 intent (r1 coder)

**Goal.** abx talks to its own Chrome on `127.0.0.1:<port>` directly, never through a proxy. Today both loopback
calls honour the environment's proxy (and, inferred, macOS's system web proxy): `chrome.ws_url` uses
`urllib.request.urlopen` and `cdp.CDP.connect` uses websockets' `connect`, whose default is `proxy=True`. With
`http_proxy`/`https_proxy` set and no loopback exception, a proxy that refuses the request makes a healthy Chrome
read as `port N is in use by another program`, and a proxy that is not running makes it read as no Chrome at all, so
abx launches a second one and fails after 15 s. After the fix:
- `ws_url` probes `/json/version` through an opener with no proxy handler (`ProxyHandler({})`);
- `CDP.connect` passes `proxy=None`;
- `abx/pyproject.toml` requires `websockets>=15`, the first release whose `connect` takes `proxy=`
  (13.1 and 14.2 do not: `r1-coder/websockets-proxy-arg.txt`).

**Out of scope.** Chrome's own proxy use for page traffic (Chrome reads its own settings; abx does not change them).
The `urlopen` calls in `stealth-check/t_abx.py` (the integration harness, not shipped). Every CDP method, the launch
flags and the allowlist: no tell or allowlist change.

**Done when / proof.**
- Tests in `abx/tests/test_launch.py` set `http_proxy`/`https_proxy` to a closed local port, and to a local proxy
  that refuses every request, with `no_proxy` unset. Against a fake Chrome that serves `/json/version` and a CDP
  websocket on one loopback port: `chrome.ensure` returns that websocket URL with no `open` call, and
  `CDP.connect` to it answers a CDP call. On main the closed-proxy case launches Chrome and the refusing-proxy case
  reports the port as held by another program; both websocket cases fail to connect (`r1-coder/red.txt`).
- The issue's own reproduction (`abx snapshot` through `cli.main` with a fake Chrome, `open` faked) run on main and
  on the branch: main fails in both proxy modes, the branch prints `ok` in both and launches nothing.
- Full unit suite green.

**Tier.** small: two one-line call-site changes (`chrome.py`, `cdp.py`) plus the dependency floor, easy to undo,
no new CDP method, no persisted state.
