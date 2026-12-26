# #363 Settings journey: turn a switch on, save, and catch the "Saved" message

**Goal.** An agent turns on a switch on an account settings page, clicks Save, and confirms the save by its
message, which the page removes 3 s after it shows. A new local fixture, `stealth-check/www/settings.html`, holds
three switches of different kinds (a checkbox input with `role=switch`, a button with `role=switch` and
`aria-checked`, a styled `<div role=switch>`) and a Save button. Save waits 400 ms (a fake request), writes the
saved settings to `#saved` and shows "Saved" in a `role=status` element for 3 s. `stealth-check/t_abx.py` drives
that journey with abx, and `skills/browser/SKILL.md` tells an agent to run `wait --text` right after the click on
Save.

**Out of scope.** abx code: the snapshot already lists switches with their checked state, and `wait --text`
already waits for text to appear. `wait --gone` belongs to #348, which is still open, so that part of the
Done-when is skipped. Real websites.

**Done when / proof.**
- Red first: the new t_abx.py checks, committed alone, fail with no fixture in the tree. Saved as
  `r1-coder/red.txt`.
- On the branch, for each switch kind on 3 of 3 fresh loads: `click` the switch, `snapshot` marks it `(checked)`,
  `click` Save, then `abx wait --text "Saved"` prints `ok` within 1 s, and `abx text` shows the change in `#saved`.
- On a fresh load, after a click on a switch and none on Save, `abx wait --text "Saved" --timeout 3` exits 1.
- The full t_abx.py run passes, with its probe-wide checks covering the settings pages. Unit suite green.
- `skills/browser/SKILL.md` says to confirm a save by its message with `wait --text` right after the click.

**Tier.** small: one fixture, one t_abx.py section, one SKILL.md bullet; no abx code, no new CDP method. The
coder writes the failing checks first. The screen was locked at start (`r1-coder/screen-state-start.txt`), so the
focus checks of the integration run will be not-exercised.
