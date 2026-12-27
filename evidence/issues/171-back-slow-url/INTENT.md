# #171 intent (coder r1, burn-down loop 4)

**Goal.** `abx back` reports the page it went back to. Today `cmd_back` sends `Page.navigateToHistoryEntry`, which
returns as soon as the navigation starts, and then runs the normal settle with no grace. Until Chrome commits the
previous page, the page being left stays live, calm and `complete`, so settle stops on it after about 0.9 s and the
act prints its `url=` (and pacing gets its domain, and the status check sees no new document). When the previous
page is not in the back/forward cache and its server is slow, an agent that reads `url=` (as SKILL.md says) thinks
back did nothing and runs it again.

**Out of scope.** Clicks or key presses that may or may not navigate (they keep `nav_s=1.5`); `back` with no
previous page (#106, closes the tab); forward; settle's own rules; new CDP methods (none needed); real websites;
port 9222 and the agent or everyday Chrome.

**Done when / proof.**
- `stealth-check/server.py` answers any request whose URL holds `nostore` after 2 s with `Cache-Control: no-store`.
- Real CLI on local pages: `abx open .../back.html?nostore`, `abx click <link to page two>`, `abx back` prints
  `url=.../back.html?nostore`. Run first on main (826c34a) and saved, to confirm the defect; then on the branch.
- `stealth-check/t_abx.py` gains that check.
- Unit (red at the tests commit, green on the fix), through the real `Run.attach()`/`cmd_back()` and a real `Tab` on
  a fake Chrome whose history navigation commits 2 s after it starts: back prints the previous page's `url=`; a back
  that commits at once (back/forward cache) and a same-document back (`#hash`) still return in well under the 1.5 s
  grace clicks get.
- Full unit suite green; one integration run (lane A).

**Tier.** small: one command in one module (`cmd_back` in `abx/abx/cli.py`), easy to undo, no new CDP method, no
real site.
