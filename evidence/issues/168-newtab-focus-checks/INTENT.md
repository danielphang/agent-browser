# #168 intent (coder r1, burn-down loop 4)

**Goal.** The integration harness `stealth-check/t_abx.py` measures focus honestly on an unlocked screen: every
`click` that opens a `target=_blank` tab (step 8 and both #106 leave-guard clicks) is exempt from the gating
"no focus steal" check, reported as its own INFO line, and held to "frontmost app restored after new-tab click";
and the harness gives the front back to the app that was frontmost before launch by PID when that app is the
operator's Chrome (same bundle id as the test Chrome), using abx's own `chrome.frontmost()` / `chrome.activate_cmd()`
instead of its private `front_info()` copy and `open -b`.

**Out of scope.** abx production code (`abx/abx/`), any focus behaviour of abx itself, other harness scripts
(`t_focus2.py`, `t_launch.py`), real websites, port 9222 / the agent or everyday Chrome.

**Done when / proof.**
- Unit (dry check, synthetic data): three new-tab clicks, each with the test Chrome frontmost during it, give no
  `stolen` entry, one INFO line each, and the restored-after check covers each of them; a non-new-tab command that
  steals is still counted. Fails on main's logic, passes on the branch.
- Unit: with the operator's Chrome (bundle `com.google.Chrome`) recorded as frontmost before launch and the test
  Chrome in front, the harness activates the operator's Chrome by PID, never `open -b com.google.Chrome`.
- Replay on recorded data: the CMDS of a recorded full run that includes the leave-guard checks
  (`evidence/issues/106-close-tab-opener/r2-verifier/it-branch-run/transcript.txt`) with the test Chrome made
  frontmost during each new-tab click: main's logic FAILs naming the two leave-guard clicks, the branch passes.
- Full unit suite green; one integration run (lane A) to show the harness still runs end to end.
- The unlocked end-to-end check (operator's Chrome really brought back by PID) is `not-exercised` if the screen is
  locked (`screen-state.txt`), left for #158 as the issue says.

**Tier.** small: one file (the harness), easy to undo, no CDP method, no abx behaviour change.
