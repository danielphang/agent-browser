# #34 — a tab the page opens during a non-act command is never adopted

**Goal.** When a page opens a new tab (its `openerId` is abx's current tab) while a non-act command runs — `wait --text`,
`snapshot`, `text`, `screenshot` — the next abx command adopts it (prints `new tab: <url>` and drives it), exactly as it
already does for a tab opened after a command returned (#4 S4 / #33).

**Cause.** `Run.close()` writes `state["seen"]` from a fresh `Target.getTargets` at command end, so a tab that appeared
during the command is recorded as already known and `attach()`'s late-tab check skips it. Only `act()` looks for new
tabs while it runs.

**Fix (chosen).** `close()` records only what abx had seen at command start (the page targets `attach()` listed) plus
the tab it now drives, instead of everything open at command end. That covers every command, removes a CDP call
from `close()`, and adds no CDP method.

**Out of scope.** Focus: abx still does not move the front between commands (DECISIONS.md, #4). `wait --text` does not
switch to the new tab mid-wait or look for its text there; the tab is adopted by the next command. The #33
late-popup integration check (separate PR).

**Done when / proof.**
- Unit: a `wait`-shaped run where tab B (opener A) appears between `attach()` and `close()`; the next command's
  `attach()` adopts B. Red on main, green on the branch (`abx/tests/test_tabs.py`).
- Integration (lane A): `stealth-check/www/waitpopup.html` opens a tab ~4 s after the click, i.e. during
  `abx wait --text`; `wait` prints no `new tab:`, the next `abx snapshot` prints `new tab: …/waitpopup.html?popup=1`.
  New gating check in `stealth-check/t_abx.py`.
- Full unit suite and integration run green; tests-untouched diff after the tests commit.

**Tier.** small (one module, `cli.py`; no new CDP method; easy to undo).
