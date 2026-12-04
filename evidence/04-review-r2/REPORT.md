# 04 code review — round 2
Stage: code review · round 2 · role: code reviewer (resumed, static) · verdict: CHANGES REQUESTED. Raw: review.txt.
Item 1 resolved badly (B's state written only at close → A adopts B's window once it leaves about:blank). Item 3 too broad
(every TimeoutError → "JS dialog?"). New: N1 same-site iframe hit → misreported as stale ref; N2 duplicate getLayoutMetrics; N3 acceptable.
Deletion plan a–h ≈ −39 lines (982 → ~943); ≤920 would drop required behaviour — orchestrator accepts ~943 target.
## Orchestrator decisions → coder
- (a) openerId IS set for rel=noopener (orchestrator check: opener-check.txt) → adopt strictly by openerId; delete orphan rule + owned_elsewhere.
- Item 3 message → "page not responding (JS dialog open, or page hung) — ask the user", exit 3.
- N1: hit in another frame → "covered by iframe". N2 + b–h: apply.
