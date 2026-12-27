# #307 intent (r1 coder)

**Goal.** The integration harness (`stealth-check/t_abx.py`) talks to its own test Chrome and its local probe server
directly, never through a proxy, as abx does since #281. Today its 24 `urllib.request.urlopen` calls (Chrome's
`/json/list`, `/json/close/<id>`, `/json/new` and the probe server's readiness wait) and its 3 websockets
`connect` calls use the default proxy settings. With `http_proxy`/`https_proxy` set and no `no_proxy`, those calls go
to the proxy, which refuses them or is not running, so the harness's own CDP helpers and test cleanup fail. After the
fix every one of those calls goes through one module-level opener with no proxy handler
(`urllib.request.build_opener(urllib.request.ProxyHandler({}))`), and each `connect` passes `proxy=None`.

**Out of scope.** abx itself (fixed in #281). Chrome's own proxy use for page traffic. `stealth-check/t_profiles.py`
(one readiness-wait `urlopen`: under a proxy the wait runs all 50 tries, then the run goes on) and `stealth-check/rt_enable.py`
(a research script against port 9333): the issue names `t_abx.py` only. No CDP method, flag or allowlist change.

**Done when / proof.**
- A new unit test file, `abx/tests/test_it_proxy.py`, sets `http_proxy`/`https_proxy` to a closed local port, and to
  a local proxy that refuses every request, with `no_proxy` unset. Against a fake Chrome that serves `/json/list` and
  a page websocket on one loopback port, the harness's standalone CDP helpers (`cdp_main_world_eval`, `thumb_boxes`,
  `crash_renderer`, `page_target`) reach it and return its answer. On main every case fails at the proxy
  (`r1-coder/red.txt`).
- The integration run (`t_abx.py`, lane A2 ports) with `http_proxy`/`https_proxy` on a closed port and no `no_proxy`
  gets the same results as the same run without a proxy.
- Full unit suite green. The test-file change needs a verifier's ruling in `DECISIONS.md` (the fix itself edits
  `stealth-check/t_abx.py` lines after the tests commit).

**Tier.** small: one test-only module, a mechanical swap at each call site, easy to undo, no new CDP method, no
persisted state.
