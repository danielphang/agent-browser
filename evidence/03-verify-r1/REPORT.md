# 03 verify — round 1
Stage: verification · round 1 · role: verifier agent (fresh) · 2026-12-03 · verdict: FAIL (1 blocker)
Written by the orchestrator from the verifier's hand-back; raw files in this folder (spec-audit.txt, skill-audit.txt, adv-*.txt).
| check | result | evidence |
|---|---|---|
| unit | 106 passed | pytest.txt |
| integration | 39 PASS, 5 FAIL = "not exercised" (screen locked) | integration.txt |
| CDP allowlist / focus:false / isolated world | met | cdp-grep.txt, spec-audit.txt |
| mouse realism seen by page | met | adv-mouse.txt |
| keys + Enter submit | met except Shift/Meta location=0 | adv-keys-enter.txt |
| pacing on non-local host | met | adv-pacing.txt |
| new tab → cross-domain SPA → date → results | works | adv-newtab-spa.txt |
| big page snapshot (18k lines, 2.8 s) | ok | adv-big-page.txt |
| stale refs / shadow DOM / error paths | partial / fail / partial | adv-stale-ref.txt, adv-date-input.txt, adv-error-paths.txt |
## Defects → orchestrator decisions (sent to coder, round 2)
1 BLOCKER frontmost() regex never matches → restore is dead code; also bundle-id keyed (daily Chrome = same id). Orchestrator
  spot-check: lsappinfo output in this session ends with `Arch=!!none`, bundleID on an inner line — confirmed.
  → parse `bundleID="…"` anywhere; key on PID; restore by PID (NSRunningApplication via JXA); skip if front PID is the agent Chrome.
2 detached node → KeyError traceback → map to stale ref; top-level handler prints `error:` + logs row.
3 shadow DOM hit test → accept shadow-including ancestry (hit is a shadow host of the target, or composed contains).
4 error screenshot line missing → print it.
5 SKILL: "hidden/off-screen = trap, never retry" too strong → re-snapshot first; trap only if still hidden in a fresh snapshot.
6 Shift/Meta location 0 → location 1 (left) / new tell C13.
7 screenshot in device px vs click CSS px → capture in CSS px; bounds-check x,y.
8 late window.open tab never adopted → at start of every command adopt unseen pages opened by the current target.
9 settle misses JS nav 1–1.5 s after click → click/press settle waits ≥1.5 s for a URL change before declaring settled; SKILL note.
10 nit: endless-changing pages → leave; note in SKILL.
