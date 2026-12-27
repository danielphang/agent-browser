# #140 intent (r1 coder)

**Goal.** The per-window caps check in `stealth-check/t_abx.py` (`check_caps`, from #12) passes for a correct abx
whatever open gaps pacing draws. Today it opens `/cap1`, `/cap2` and `/cap3` on `[::1]` under a 2/30s cap and
expects the cap to make the third open wait. Before each act, `Pacer.before` waits for the later of two times: the
end of the open gap the previous act drew (log-normal, median 5 s) and the moment the cap frees a slot. When the
gaps run long, the gap ends after the cap frees the slot. The third open then waits for the gap with no cap logged,
and the check fails. In the loop-3 mutation run for the key-location fix (#72), cap2 waited 26.2 s for its gap.
The same race failed the check under a 2/20s window while it was being built (#12,
`evidence/issues/12-pacing-window-caps/r1-coder/integration-flaky-20s-window.txt`).

After the fix the check drops `::1`'s next-slot entry from `pacing.json` before each of the three opens, so the
open gap is zero and only the cap can make an open wait. The act history the cap counts stays. The 2/30s cap,
the three opens and both checks' conditions stay as they are.

The issue suggests `ABX_PACE=0` for the three opens. `Pacer.before` returns before it looks at caps when
`ABX_PACE=0` (`pace_skipped`; `abx/tests/test_pace.py::test_caps_skipped_where_pacing_is`), so the cap would never
fire and the check would always fail. The issue's other suggestion, a 2/60s cap, makes the race rarer without
removing it, and adds about 30 s of waiting to every run.

**Out of scope.** abx itself: how `pace.py` samples gaps or combines them with caps. The 429, challenge and other
`[::1]` checks. What either caps check asserts.

**Done when / proof.**
- A new unit test file, `abx/tests/test_it_caps.py`, loads the harness and runs `check_caps` with a stand-in
  for `abx open` that paces through the real `pace.Pacer` on a fake clock with every gap fixed. With 26 s gaps
  (the issue's draw) both caps checks pass. On main they fail (`r1-coder/red.txt`). A control case, an abx that
  paces nothing, still fails both checks.
- Full unit suite green. One integration run on lane A2 ports, with both caps checks passing.
- The fix edits lines of `stealth-check/t_abx.py` after the tests commit, so it needs a verifier's ruling in
  `DECISIONS.md`.

**Tier.** small: one function in the test harness, easy to undo, no abx code, no new CDP method, no persisted state.
