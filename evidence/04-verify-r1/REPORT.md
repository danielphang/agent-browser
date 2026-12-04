# 04 verify — round 1 (verify r4 overall)
Stage: verification after review fixes · role: verifier (resumed) · verdict: FAIL (1 high)
unit 110; integration 41/44 (3 locked). Shadow overlays refused, date input, honeypots, far scroll targets, alert → exit 3 (after 15 s),
concurrent agent creation, two-agent pacing (clicks 1.94–3.72 s apart), stale refs, new-tab SPA, mouse/keys, exit-2 validation, allowlist: all pass.
Defect: agent a adopts a new agent's window during a's click (3/3) — same root cause as review r2 item 1 → fixed by openerId-only adoption.
Nits: alert costs 15 s per command; ~30000 px target takes 31 s by wheel (SKILL: use `scroll` first).
