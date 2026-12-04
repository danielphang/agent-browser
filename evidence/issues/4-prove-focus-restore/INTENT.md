# Issue #4 — prove focus restore end to end

**Goal:** show, with raw output, that abx never leaves the user's frontmost app replaced by the agent Chrome: the 3
front-app checks in `stealth-check/t_abx.py` that were NOT EXERCISED during the build (screen locked) now actually run
and pass, and measure the launch-time flicker that DECISIONS.md marked [UNTESTED].

**Out of scope:** changing the restore logic itself (only if the proof shows it broken); real websites; the agent
Chrome on 9222 / ~/.agent-chrome.

**Done when / proof:**
- `uv run --project abx python stealth-check/t_abx.py` run with the screen unlocked (frontmost != loginwindow): all
  gating checks PASS, including `launch: frontmost app restored after launch`, `focus: no focus steal during
  commands (lsappinfo)` and `focus: frontmost app restored after new-tab click`; raw stdout + results.json +
  focus-samples.json saved.
- A cold-launch run (no Chrome on the throwaway port) with `lsappinfo front` before, and at 1 s / 3 s after `abx open`,
  showing the same app frontmost before and after.
- The flicker measured: a new INFO line in t_abx.py reports how long the test Chrome was frontmost during launch;
  DECISIONS.md / REPORT.md updated from [UNTESTED] to the measured number.

**Tier:** small (no production code change expected; test harness gains one non-gating measurement).
