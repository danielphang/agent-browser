# #350 `abx tabs` lists the agent's own tab chain, with the current tab marked

**Goal.** An agent that clicked through links opening new tabs can ask abx which tabs it has and which one it is in.
`abx tabs` is a new observe command. It reads `Target.getTargets` once and walks `openerId` from the current tab up
to the topmost tab that is still open (the agent's window, unless a tab in between was closed). It prints one line
per tab, `- <url> · <title>`, root first, each tab indented under the tab that opened it, and the current tab ends
in `(current)`. It also lists the tabs that a tab in that chain opened and abx did not adopt (several results opened
from one list). It never lists any other tab: one the user opened, another agent's window, or a tab that only a
listed sibling opened. The tabs on the chain above the current one are the tabs `back` returns to, one level per
closed tab.

**Out of scope.** Switching to an earlier tab: that needs `Target.activateTarget` or `Page.bringToFront`, both on
the never list in `abx/tests/test_allowlist.py`. Per-tab history depth (it would need a session on every tab). Any
new CDP method. Real websites.

**Done when / proof.**
- Unit (`abx/tests/test_tabs.py`, added lines in the tests commit, red before the code): with a fake browser of page
  targets, `abx tabs` prints `ok` and the chain root first with the current tab marked; a tab the chain opened is
  listed under its opener; a tab with no opener, another agent's window and its child, and a tab only a sibling
  opened are not listed. With the current site held in `pacing.json` and `ABX_MAX_WAIT=0`, `abx tabs` still prints
  `ok`, leaves `pacing.json` as it was, and sends nothing but `Target.getTargets` and the session attach every
  command makes.
- Integration (`stealth-check/t_abx.py`, own agent and `ABX_HOME`, in the tests commit): `tabs.html` ->
  `tabs2.html` -> `tabs3.html`, each a `target=_blank` click. A page target the check opens through Chrome's
  `/json/new` is open too. `abx tabs` prints three lines, root first, `tabs3.html` marked current, and no line for
  the foreign tab. After one `back` it prints two lines, `tabs2.html` marked current. The probe on `tabs3.html`
  counts no input during `abx tabs`, and the frontmost app does not change during it.
- `abx/tests/test_allowlist.py` passes unchanged (no CDP method added).
- SKILL.md, README.md and DESIGN-abx.md describe the command; DESIGN-abx.md's non-goal line says switching tabs
  stays out; DECISIONS.md records the decision.

**Tier.** small: one module (`cli.py`), one read-only command built from a method already on the allowlist. The
coder writes the tests first.
