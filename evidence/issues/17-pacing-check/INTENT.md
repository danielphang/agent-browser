# Issue #17 — acceptance check 11 (pacing) is gradable; pacing waits proven locally

**Goal:** ACCEPTANCE.md check 11 can pass whenever abx's pacing actually held, however slowly the agent thinks: it
asks that no two acts on one site are closer than a named pacing floor, not that `waited_s` > 0. The floor is a real
constant in `abx/pace.py` (`FLOOR_S`, 1 s) so the check grades something abx guarantees (today gaps are log-normal
with no lower bound: ~1 % of act gaps fall under 1 s). Waits themselves are proven by an integration check that fires
acts back to back on one non-localhost domain served locally. Part A of ACCEPTANCE.md also lets the naive agent read
and append `skills/browser/sites/`, which SKILL.md tells it to use.

**Out of scope:** changing the gap distribution (medians, sigma), multi-window caps / Retry-After (D1/D12), skipping
pacing for `*.localhost`, any real website.

**Done when / proof:**
- Unit: `test_pace.py` gains tests that a tiny log-normal draw is clamped to `pace.FLOOR_S` (scaled by the challenge
  multiplier) — red before (r1-coder/red.txt), green after (r1-coder/pytest.txt), no existing test changed
  (r1-coder/tests-diff.txt).
- Integration: `stealth-check/t_abx.py` gains a paced section on `http://pace.localhost:<port>/` (Chrome resolves
  `*.localhost` to loopback; abx does not skip pacing for it) with ABX_PACE unset: `abx open` then `abx press Tab`
  twice back to back; gates `waited_s` > 0 on both presses in actions.jsonl, consecutive act starts (ts+waited_s)
  ≥ FLOOR_S apart, and the page's own keydown wall times ≥ FLOOR_S apart. Run by lane A / the verifier (this coder is
  not lane A, so integration is `not-exercised` here).
- Docs: ACCEPTANCE.md check 11 and Part A reworded; DESIGN-abx.md pacing section and DECISIONS.md note the floor.

**Tier:** small (one-line clamp in pace.py, docs, one test section).
