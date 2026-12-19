# #209 intent (r1 coder)

**Goal.** The integration harness (`stealth-check/t_abx.py`) counts toward a command only the input events the probe
page logged after that command started. Today `in_window` opens each command's event window 300 ms before its `t0`.
When the previous `abx type` returns soon after its last keyup, that keyup falls inside the next command's window.
The focusable-icon check (#164 V1) and the custom-select check (#164 RV1) then fail on a key the command never sent.
The page stamps each event with `Date.now()`, and the harness takes `t0` with `time.time()` just before it starts
`uv run abx`. Both read the same system clock, so no event a command causes can carry a time before its `t0`. After
the fix the window starts at `t0` and still ends 300 ms after `t1`. The change applies to every `in_window` caller
(`keys_in`, `clicks_in`, the range check's change events and the non-ASCII check's input events), because each one
can pick up the previous command's last event in the same way.

**Out of scope.** abx itself (how long `abx type` takes to return after its last key). The trailing 300 ms pad.
What any check asserts: no check's condition, expectation or name changes. No CDP method, flag or allowlist change.

**Done when / proof.**
- A new unit test file, `abx/tests/test_it_key_window.py`, loads the harness and feeds it a probe log in which the
  previous command's last keyup (and, separately, its last mousedown) sits 250 ms before the command's `t0`.
  `keys_in` and `clicks_in` list only the command's own events, all of them. On main both tests fail
  (`r1-coder/red.txt`).
- Replay of recorded runs: every saved `t_abx.py` run whose probe log is still on disk, fed to main's and the
  branch's harness. Main's `keys_in` reproduces each recorded V1/RV1 FAIL; the branch's gives only the command's own
  keys, all on the checked field, for every recorded run, FAIL and PASS alike.
- Full unit suite green; one integration run on lane A2 ports. The fix edits a line of `stealth-check/t_abx.py` after
  the tests commit, so it needs a verifier's ruling in `DECISIONS.md`.

**Tier.** small: one line in the test harness, easy to undo, no abx code, no new CDP method, no persisted state.
