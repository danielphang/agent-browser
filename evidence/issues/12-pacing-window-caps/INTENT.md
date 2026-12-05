# #12 Pacing: per-window caps per site — intent (coder, round 1)

**Goal.** Besides the log-normal gap, abx enforces per-domain budgets over several windows (10 s, 1 min, 10 min,
1 h, 24 h), so a long `/loop` or a big task cannot exceed a human-plausible number of acts per site (TELLS D1). Caps
have defaults in code and can be overridden in `~/.abx/pacing.json` under `"caps"` (`"*"` for every site, or per
domain; `null` turns a window off). A cap hit **waits**, and says so on stderr before sleeping
(`paced: waiting 12.3s (cap 2 per 20s on ::1)`); the action log row records the wait (`waited_s`) and the cap that
caused it (`cap`). Never a silent failure.

**Out of scope.** Retry-After (#13 done), challenge-multiplier changes, per-IP or per-query caps (abx has one IP and
does not know "queries"), scaling caps with the challenge multiplier, dwell by page length (D2).

**Done when / proof.**
- Unit tests (fake clock) in `abx/tests/test_pace.py`: third act under a `2 per 20s` cap waits until the first slot +
  20 s and announces it; default caps are never exceeded in any window over a long run; per-domain override beats
  `"*"` beats defaults, `null` disables a window; history persists across processes and is pruned to the longest
  window; a landed (redirect/cross-site) domain is counted; localhost / `ABX_PACE=0` skip caps; a bad window key is a
  clear error. Red run saved before implementation (`r1-coder/red.txt`), green run after (`r1-coder/unit.txt`).
- Integration (`stealth-check/t_abx.py`): pacing on, a 200-answering server on `[::1]` (paced, not localhost),
  `pacing.json` caps `{"::1": {"30s": 2}}` (before the challenge check, multiplier 1); three `abx open`s — the third waits (stderr `paced: waiting … (cap 2 per
  30s on ::1)`), its `actions.jsonl` row has `waited_s` > 0 and `cap: "2/30s"`, and the server sees the third request
  >= 30 s after the first. Saved in `r1-coder/integration.txt` + `r1-coder/integration/`.

**Tier.** standard→ treated as *small* per brief (one module, pace.py, plus a log field; no new CDP method; easy to
undo). Stealth-relevant (D1) so docs updated: DESIGN-abx.md, TELLS.md D1, DECISIONS.md, SKILL.md, README.md,
CONTRACT.md.
