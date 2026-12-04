# 04 code review — round 1
Stage: code review · round 1 · role: code-reviewer agent (fresh, static only) · 2026-12-03 · verdict: CHANGES REQUESTED
Raw review: `review.txt`. pytest 110 pass; ruff: blind-except/check= nits; vulture clean. No stealth regressions (allowlist,
isolated world only, no programmatic focus/scroll, realistic event fields).
## Orchestrator decisions (→ coder, bundled with verify r3)
Accept all: 1 orphan-tab adoption across agents (skip targetIds owned in agents/*.json AND never adopt about:blank orphans);
2 atomic state write (tmp + os.replace) + read inside try; 3 JS dialog → TimeoutError after input → clear message, exit 3,
SKILL note; 4 pacer.after in finally; 5 close in own finally; 6 restore_front around agent window creation; 7 flock around
Chrome ensure; 8 reserve pacing slot under lock; 9 wait/text via read(); 10–15 simplifications; 16–18 SKILL fixes (usage
errors exit 2 before Chrome; document `url=?`, settle timeouts 10 s / open 20 s).
