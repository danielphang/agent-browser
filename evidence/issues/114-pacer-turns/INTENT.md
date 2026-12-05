# #114 Pacer.after keeps a slot another agent put on the paced domain

- **Goal**: two agents on one site keep taking turns, and a 429/503 hold survives an act that was running when it was
  set. `Pacer.before` reserves the next agent's turn (`next = slot + gap`); `Pacer.after` then wrote `now + gap` over
  whatever was there. If agent B reserved a turn, or another agent's 429 set a 2-30 min hold, while A's act ran, A's
  `after()` moved `next` back, so A's next command could act at the same moment as B (0 ms apart) or retry the held
  site after ~2.5 s. Fix at that write: `after()` replaces only the value its own `before()` reserved; any other
  value (another agent's turn, a hold, the landed domain's slot) it only ever moves later.
- **Out of scope**: the gap distribution itself (D1 lognormal, caps); `Pacer.response`; cli.py; any CDP method;
  making text refs clickable (done by #89). Issue items V3 and R2 are already resolved on main by #89 (t_abx.py check
  57 asserts `error: not clickable (not an element)` for `type` on a StaticText ref; the SKILL.md sentence R2 quoted is
  gone), so only a one-line note for them.
- **Done when / proof**: FakeTime unit tests in `abx/tests/test_pace.py`, red on main's code and green on the branch:
  two Pacers on one file, the A/B/A sequence leaves A's next slot at or after B's reserved gap, for 50 seeds; a 429
  hold set by another Pacer mid-act survives `after()`. A guard test that a single agent's next slot is still
  `act end + sampled gap` (no D1 skew; green on both). The existing D1 tests in test_pace.py pass unchanged. A
  fake-clock simulation (`r1-coder/turns_sim.py`, 2000 seeds) run on main's code and on the branch shows the
  collision and the erased hold gone and the single-agent median gap unchanged. Full unit suite green.
  DESIGN-abx.md describes the rule (R1).
- **Tier**: small. One module (`pace.py`, a few lines), no state format change, no CDP method, revert is one commit.
  It touches D1 timing, so the single-agent gap is guarded by a test and measured main vs branch.
