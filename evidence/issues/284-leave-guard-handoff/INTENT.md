# #284 intent (coder, round 1)

**Goal.** When an act's navigation (`abx back` through history, `abx open`, or any act whose click or key leaves the
page) makes Chrome ask "Leave site?", abx no longer prints `ok` (back) or a plain `navigation failed` (open) with a
hint to rerun with `--dialog accept`. It answers Stay as before, so the page and what the user typed there are kept,
and then ends the act with an exit-3 hand-off like the close path's (`close_to_opener`, #106): line 1
`error: this page asks before leaving ("Leave site?") and abx stayed on it — ask the user whether to leave …`, the
dialog line without the `--dialog accept` hint. SKILL.md gives the choice to the user on every path, and says the
agent leaves (`--dialog accept`) only on the user's word.

**Out of scope.** The close path itself (#106; #146 / PR #232 for what follows a close), which keeps leaving
Chrome's dialog up for the user; alert, confirm and prompt handling (unchanged, hint included); what `--dialog accept`
does (still leaves, as on main); new CDP methods or calls (none).

**Done when / proof.**
- Unit (`abx/tests/test_leave_site.py`, through `cli.main`): `back` (history path) and `open` on a page whose
  navigation raises `beforeunload` exit 3 with that line 1, print no `ok`, no `url=` and no `--dialog accept`, answer
  Stay and keep the agent on its tab; `--dialog accept` still leaves (exit 0, `dialog: beforeunload "" -> accepted`).
  Red on main first.
- Integration (`stealth-check/t_abx.py` checks 192/193, the issue's Done-when): in the agent's own window,
  `open page2.html`, `open leaveguard.html`, click Arm, then `abx back` and `abx open page2.html` each exit 3, print no
  `ok`, and the next snapshot still reads `leaveguard.html`. The existing close-path checks (77, 78) pass.
- Full unit suite green.

**Tier.** small: one module (`abx/abx/cli.py`) plus docs, easy to undo, no new CDP method.
The screen was locked at start (`r1-coder/screen-state.txt`): focus/frontmost checks will be not-exercised.
