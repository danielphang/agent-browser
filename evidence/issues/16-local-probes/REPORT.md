# Issue #16 — local probes for A4, A11, B3: report

Closes #16

## What changed
Test infrastructure only. No abx code, allowlist, CDP method, DECISIONS.md or skill change (`r1-review/scope.txt`).
- `stealth-check/www/probe.js` logs three new fields per probe post:
  - `hw` (A4 headless traits): unmasked WebGL renderer, screen size, Notification permission compared with `permissions.query`, and outer vs inner window size.
  - `ctx` (A11): userAgent, platform, languages, hardwareConcurrency and time zone from the main frame, a fresh same-origin iframe and a dedicated Worker, plus a diff between them.
  - `b3` (B3): 13 DOM APIs wrapped in the main world. Any caller stack frame that does not come from the page origin is counted as foreign.
- `stealth-check/www/index.html`: a `?tamper=1` control that overrides hardwareConcurrency in the main frame only.
- `stealth-check/t_abx.py` (tests commit dc2d8b9): new gating checks for A4, A11 and B3, plus two controls. The A11 control uses the tamper page. The B3 control has the test itself (not abx) send a raw main-world `Runtime.evaluate`. Control pages are excluded from the A4/A11/B3 gates.
- `TELLS.md`: A4, A11 and B3 are now marked TESTED locally.

## Proof
| check | result | evidence file |
|---|---|---|
| New checks are red on the tests commit (the probe has no such fields yet) | fail, as intended | `r1-coder/red.txt` |
| Unit suite: 160 passed (coder, verifier, reviewer) | pass | `r1-coder/unit.txt`, `r1-verifier/unit.txt`, `r1-review/unit.txt` |
| No test changed after the tests commit; no abx/ change | pass | `r1-verifier/test-diff.txt`, `r1-review/scope.txt` |
| Integration re-run by the verifier, A4: no headless traits (ANGLE Metal / Apple M4 Max, 3840x1620, outer 1200x1546 > inner 1200x1459, default/prompt) | pass | `r1-verifier/integration.txt` (line 57) |
| A11: iframe and worker agree with the main frame on all 5 gated pages | pass | `r1-verifier/integration.txt` (line 58) |
| B3: 0 foreign frames across 13 hooks on all 5 gated pages | pass | `r1-verifier/integration.txt` (line 59), `r1-verifier/integration/probe-abx.jsonl` |
| A11 control flagged (hardwareConcurrency 17 vs 16) | pass | `r1-verifier/integration.txt` (line 42) |
| B3 control flagged (`querySelector: at <anonymous>:1:10`) | pass | `r1-verifier/integration.txt` (line 43) |
| Full integration: 49 PASS, and the only 3 FAILs are focus checks marked NOT EXERCISED | pass | `r1-verifier/integration.txt` (line 96) |
| Adversarial B3: an abx-style isolated-world evaluate and callFunctionOn give foreign 0; a main-world callFunctionOn and playwright/pptr sourceURLs are flagged | pass | `r1-verifier/adversarial.txt`, `r1-verifier/adversarial-headless.txt` |
| Adversarial A11: an init-script languages override and Emulation.setUserAgentOverride are flagged | pass | `r1-verifier/adversarial.txt` |
| A4 negative control: `--headless=new` throwaway Chrome trips `screen` (800x600) | pass | `r1-verifier/adversarial-headless.txt` |
| Rebased branch (on origin/main 9867a6b): full unit suite, 160 passed | pass | `rebased-tests.txt` |
| Gates: coder pass, verifier pass, reviewer pass | pass | `gates.txt` |

## Unproven / not-exercised
- **Integration focus checks** (launch restore, no focus steal, new-tab restore) were not exercised: the screen was locked (frontmost=com.apple.loginwindow). This change does not touch them.
- **A4 sub-checks `gl`, `outer` and `notif`** have never been seen to trip. On this Mac, `--headless=new` still reports the Metal GPU and outer > inner, so only `screen` is proven as a detector (V1/R2).
- **B3 limits**: a main-world evaluate whose sourceURL spoofs the page origin is not flagged, and neither is main-world code that touches only unhooked APIs (`r1-verifier/adversarial.txt`). The check is a regression guard for abx, which evaluates only in its isolated world, not a general detector (V3).
- The **reviewer did not re-run integration**. Only lane A runs it, and the coder and verifier runs are saved.

## Deferred should-fix / nits (none blocking, no should-fix)
- R1: the `CONTROL_TAGS` comment in `t_abx.py:295` says "probe-wide checks", but only the A4/A11/B3 gates filter on it.
- R2/V1: reword the TELLS A4 row. The point is that `headless=new` trips `screen` only, not "no negative control".
- R3/V2: a load's first probe post can carry outer [0,0] and `ctx` null, so A4/A11 could fail falsely if a page is left within about 150 ms of load. That would be a flake, never a false pass, and no gating run has shown it. Fix it only if it flakes. The related tell is filed as a new issue (outer=0 on hidden pages).

## Decisions made without the user
- No A4 control was added to `t_abx.py`: a control would need `--headless` or other launch flags on the throwaway Chrome. The verifier showed one ad hoc instead (`r1-verifier/adversarial-headless.txt`).
- The B3 control sends a raw `Runtime.evaluate` from test code, not from abx. It is not added to the abx allowlist because abx never sends it.
- All three reviewer nits were deferred rather than fixed before merge, because each changes only a comment or wording or covers a flake no run has shown.
- The PR was merged under the burn-down merge rule, with all gates pass and the unit suite green on the rebased branch.
