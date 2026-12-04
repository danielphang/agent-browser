# 03 verify — round 3
Stage: verification · round 3 · role: verifier (resumed) · 2026-12-03 · verdict: PASS with 1 should-fix
unit 110 pass; integration 41/44 (3 front-app checks not exercised: screen locked). R1 fixed (1 s/1.5 s ×3); 2.5 s delayed nav
reports old page (documented limitation); open-shadow covered refused; honeypots refused; stale refs; new-tab SPA; mouse/keys; allowlist 17 methods.
New should-fix: overlay inside a CLOSED shadow root still clicked (page.py:37; page evidence/03-verify-r1/pages/shadowcovc.html).
## Orchestrator decision (DESIGN v2.3)
Hit test via `DOM.getNodeForLocation {x, y, includeUserAgentShadowDOM:true, ignorePointerEventsNone:false}` (browser-side, not
page-observable) → resolve hit in isolated world → ok iff walking up from hit (parentNode, else getRootNode().host) reaches the target.
Replaces the JS elementFromPoint/shadow-descent logic. Added to DESIGN allowlist and test_allowlist.py ALLOW (orchestrator test change).
Coder must confirm it works without DOM.enable; if it requires DOM.enable, fall back to current logic and report.
Unproven until unlocked: JXA-by-PID restore (daily Chrome case) + 3 front-app integration checks.
