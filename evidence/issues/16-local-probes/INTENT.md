# Issue #16 — local probes for A4 (headless traits), A11 (cross-context consistency), B3 (evaluate stack signatures)

**Goal.** The local probe page (`stealth-check/www/probe.js`) measures three tells that TELLS.md lists as TODO, and
`stealth-check/t_abx.py` gates on them, so a regression in abx (or in how Chrome is launched) that brings one of them
back fails the integration test:
- **A4** headless traits: WebGL unmasked renderer is a real GPU (not SwiftShader / llvmpipe / software), screen is not
  800×600, the window is bigger than its viewport (outer > inner), and Notification permission is consistent with
  `permissions.query` (headless reports `denied` vs `prompt`).
- **A11** cross-context: a same-origin iframe and a dedicated Web Worker report the same userAgent, platform,
  languages, hardwareConcurrency and time zone as the main frame.
- **B3** evaluate stack signatures: the page wraps DOM APIs a driver touches (querySelector*, getElementById,
  elementFromPoint, getBoundingClientRect, getComputedStyle, getAttribute, innerText/textContent/title/readyState
  getters) and inspects `new Error().stack` on every call; any frame not from the page's own origin
  (`<anonymous>:1:N`, `__playwright_evaluation_script__`, `pptr:`…) is counted as foreign.

**Controls (the probes must be able to fail).** A11: `index.html?tamper=1` overrides
`Navigator.prototype.hardwareConcurrency` in the main frame only; the probe must report a disagreement there. B3: the
test itself sends a raw CDP `Runtime.evaluate` into the **main** world of a `tag=b3ctl` page (test code, not abx; no
Runtime.enable); the probe must report a foreign frame there. Both control pages are excluded from the gating checks.
A4 has no control (SwiftShader can't be forced without launch flags), its probe is a plain read.

**Out of scope.** No abx code change (abx already never emulates and evaluates only in its isolated world); no new CDP
method in abx; no real sites; A2/A6 screenshots; B4 natives.

**Done when / proof.** New gating checks in `t_abx.py` fail on the tests commit (probe has no such fields —
`r1-coder/red.txt`) and pass after the probe change (`r1-coder/integration.txt`, raw probe log
`r1-coder/integration/probe-abx.jsonl` with `hw`, `ctx`, `b3` fields); controls flagged; unit suite green
(`r1-coder/unit.txt`); no test changed after the tests commit (`r1-coder/test-diff.txt`). TELLS A4/A11/B3 → TESTED.

**Tier.** small/standard: test infrastructure only (probe page + integration test), no abx behaviour change.
