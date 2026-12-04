# Issue #33 — integration check for a late popup

**Goal.** `stealth-check/t_abx.py` covers the case it is blind to today: a page that calls `window.open` *after* the
abx command returned (#4 S4). Its "no focus steal" check only samples inside each command's window, and the
harness's `restore_front_if_chrome()` re-activates the previous app before every command, so a steal between commands
was invisible.

**What the run will show.**
- Gating: the late tab is opened after `abx click` returned (the click's output has no `new tab:`), and the *next*
  command adopts it (`new tab: …/late.html?popup=1`). Adoption is unit-tested (`test_focus.py::
  test_late_popup_is_adopted_without_moving_focus`), but no real-Chrome run covered it.
- INFO (non-gating): how long the test Chrome was frontmost between the click returning and the next command, and
  whether it is still frontmost after that command. Since #4/#26 abx deliberately does not take the front back
  between commands (DECISIONS.md, Known gaps), so this is measured, not asserted. The next command is run without the
  harness's restore, so the gap is not hidden.

**Out of scope.** Changing abx's focus behaviour (the late-popup focus question stays open in DECISIONS.md); any
real website; any CDP method change.

**Done when / proof.** A `t_abx.py` run on the branch prints the new PASS line and the two INFO lines with the
measured gap; unit suite green; diff touches only `stealth-check/` (+ docs). Screen locked → the INFO focus numbers
are recorded as not-exercised.

**Tier.** small (test harness only, one file + one local page, easy to undo).
