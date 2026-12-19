# #289 A crashed tab ("Aw, Snap!") is recovered by `abx open`, not handed off as a JS dialog

**Goal.** When the agent tab's renderer has died, `abx open <url>` loads the URL in that tab and prints `ok` and
`url=`, the way a person reloads a crashed tab by typing the URL. Today every command, `open` included, waits 15 s and
exits 3 with `page not responding (JS dialog open, or page hung)`. SKILL.md then sends the user to look for a dialog
that does not exist. The cause is the order of steps in `Run.act`: it reads the outgoing document (`doc_of`, which
needs the renderer) and runs `ready_tab` (`Emulation.setFocusEmulationEnabled`, `Page.enable`, which need it too)
before `cmd_open` sends `Page.navigate`, which the browser answers on its own.

**Out of scope.** Recovering a crashed tab on any command other than `open` (snapshot, click, back keep the exit-3
hand-off; its text and SKILL.md say `abx open <url>` reloads a crashed tab). Detecting a crash with a new CDP method or
event (`Inspector.targetCrashed` needs `Inspector.enable`, off the allowlist). A crashed iframe. Making the 15 s CDP
timeout shorter for other hangs.

**Done when / proof.**
- `abx/tests/test_hung_page.py`, added lines only: a fake page session that answers only `Page.navigate` and
  `Page.getNavigationHistory` (a dead renderer) makes `abx open <url>` print `ok` and a `url=` line, exit 0; red on
  main (exit 3). The existing hung-page test (nothing answers) still exits 3 on `snapshot`.
- `stealth-check/t_abx.py`, added in the tests commit: a check crashes the agent tab's renderer (test-side raw CDP),
  then `abx open <probe url>` prints `ok` and `url=<probe url>`. A second check leaves a real JS alert open in the
  agent tab (opened by the page outside any abx act) and `abx open <url>` still exits 3 with the hand-off, the alert
  still open and the tab not navigated.
- The exit-3 text names a crash, and SKILL.md's exit-3 bullet says `abx open <url>` reloads a crashed tab.

**Tier.** standard. One function (`Run.act` and the `open` path) changes when abx talks to the outgoing page. No new
CDP method is planned; a spike (`r1-coder/repro/`) measures how a crashed tab and a dialog-blocked tab answer each
allowlisted method first, because `open` must not dismiss a dialog the user has not seen.
