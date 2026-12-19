# #146 intent (r1 coder)

**Goal.** When the agent's current tab closes without abx closing it, abx continues in the tab that opened it. Today
the next command opens a fresh agent window. Two cases. (1) The page closes its own tab during an act, for example a
seat, date or sign-in picker that calls `window.close()` from its click handler. The act should return in about 2 s
with `closed tab: <url>` and the opener's `url=` line. Today it takes 26 s and prints `settle: timeout` / `url=?`.
(2) The tab is gone by the next command, for example a late `window.close()`, the user choosing "Leave" after `back`
handed a "Leave site?" to them, or a close slower than `back`'s 2 s wait. The next command should print
`closed tab: <url>` and continue in the opener. A new window opens only when the opener is gone too. Also in scope:
`back`'s exit-3 message names the slow close as well as "Leave site?" (#146 item 2); R106-1, where `back` re-reads the
history after the pacer wait; and R106-2, a ruling on the visibility scaffolding in `test_back_close.py`.

**Out of scope.** A non-act command (`snapshot`, `text`, `wait`, `screenshot`) whose tab closes while it runs ends in
an error. The next command then continues in the opener. abx never shows or activates a tab (`Target.activateTarget`
and `Page.bringToFront` are on the NEVER list, TELLS B11 residual (a)). `back`'s 2 s wait is unchanged. #145 (`back` in
the agent window) is not touched. No new CDP method.

**Done when / proof.**
- Unit, `abx/tests/test_tabs.py`: a tab gone since the last command, with its opener open, continues in the opener
  with `closed tab:` and sends no `Target.createTarget`. With the opener gone too, a new window opens as today. A
  chain A → B → C closes back to B, then to A.
- Unit, `abx/tests/test_tab_closes.py`: a fake Chrome on a websocket sends what real Chrome sent in
  `r1-coder/repro-main.txt` (spike): `Target.detachedFromTarget`, then error -32001 on the closed session. `abx press
  Enter` in a tab whose Enter closes it exits 0 within 5 s with `closed tab:` and the opener's `url=`. The next
  command runs in the opener with no new window.
- Unit, `abx/tests/test_back_close.py`: after the "Leave site?" hand-off, if the tab then closes, the next command
  continues in the opener. The hand-off message names the slow close. `back` goes to the entry before the current one
  as the history stands after the pacer wait.
- Integration, `stealth-check/t_abx.py` with `www/selfclose.html` and `selfclose-popup.html`, the issue's Done-when.
  The closing click returns in under 5 s with `closed tab:` and the opener's `url=`. The next snapshot shows the opener
  with the picked seat and the typed notes, and no page was added. A late close (6 s after the click, so after the click returned) is followed by a
  command that continues in the opener with `closed tab:`.
- The same `repro.py` run on main and on the branch: `r1-coder/repro-main.txt` vs `r1-coder/repro-branch.txt`.

**Tier: standard.** The change spans `cli.py`, `page.py` and `cdp.py`. The agent-state JSON gains two optional,
re-derivable keys, `opener` and `url`. A state file without them behaves as today, with a new window. There is no new
CDP method, no input or stealth change, and no real site.

## Design note

Data shape. The agent state remembers, for the current tab, `opener` (Chrome's `openerId` for it) and `url` (its last
known URL). They are written whenever abx makes a tab current (`switch_to`, from `Target.getTargets`), and `url` is
also written at the end of each command (`close()`, from the URL the command read). Chrome stays the source of truth
while a tab is open. The state copy is used only once the tab is gone. A chain works without a list: when abx
continues in the opener, it records the opener's own `openerId`.

Detecting a closed tab. Chrome answers every call on a closed tab's session with error code -32001 ("Session with
given id not found."), after a `Target.detachedFromTarget` event (`r1-coder/repro-main.txt`, spike). `CDPError` keeps
the code. `Tab.send` raises `TabClosed`, which is not a `CDPError`, when that error comes back on the page's own
session. An out-of-process frame's session going away is not the page closing, and stays a `CDPError`. `TabClosed`
bypasses `Tab.read`'s retry-on-navigation, `settle`'s loop and the stale-ref mapping, which are what cost the 25 s.
Rejected: the event, because it adds a protocol token to the allowlist scan, and polling `Target.getTargets` on every
failed read, because it adds browser calls on every navigation.

Where it is handled. `act` catches `TabClosed` from its `fn` and from adopting a new tab, prints
`closed tab: <state url>`, and switches to the remembered opener; then the act ends as usual (`url=` of the opener). No
opener open: `error:` and the next command opens a new window. `attach` checks for a remembered target that is gone
with its opener open, prints `closed tab: <url>`, and continues there. It prints one line, like the `new tab:` line
`attach` prints for a late tab; the command's own output then shows where it is.
