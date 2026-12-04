# 03 verify — round 2
Stage: verification · round 2 · role: verifier (resumed) · 2026-12-03 · verdict: PARTIAL
unit 109 pass (pytest.txt); integration 41 PASS / 3 FAIL = front-app checks not exercised, screen locked (integration.txt).
| # | status | evidence |
|---|---|---|
| 1 | parse + PID logic correct; JXA activation unproven | d1-focus-review.txt |
| 2,3,4,6,7,8 | fixed | d2-stale-ref.txt, d3-shadow-date.txt, d6-keys-mouse.txt, d7-screenshot-bounds.txt, d8-late-windowopen.txt |
| 5 | mostly fixed | SKILL.md:119 |
| 9 | REGRESSED: JS nav 1.5 s after click → `CDPError ... Cannot find context` exit 1 after a successful click (3/3) | d9-delayed-nav.txt |
| new | shadow hit test accepts any shadow host → covered button inside same shadow root "clicked" the overlay (guard bypass) | d3-shadow-date.txt |
## Orchestrator decisions → coder r3 (final round under the 3-round cap)
- R1: every post-action read (settle, location, title, new-tab check) tolerates context-destroyed/no-frame errors: recreate world, keep polling; an act that dispatched input never exits 1 for a read error after it.
- R2: hit test = descend `elementFromPoint` through OPEN shadow roots to the deepest hit `h`; ok iff `h` is the target or a shadow-including descendant of it, or (closed/UA shadow, e.g. native date input) `h` has no open shadowRoot and is a shadow-including ancestor host of the target. Add a probe/unit fixture for the covered-in-shadow case.
- D1: restore with `open -b <bundle>` (proven here) when the recorded app's bundle differs from Chrome's; JXA-by-PID only when it is also com.google.Chrome (daily Chrome). Re-check front after 300 ms and retry once. At launch, watch for late activation up to 2 s.
