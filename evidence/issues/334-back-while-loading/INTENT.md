# #334: `abx back` while a page is still loading

**Goal.** `abx back` started while Chrome holds the tab for a pending navigation goes back and prints the page it
lands on, with exit 0. On main it makes two held calls (about 30 s) and exits 1 `error: the page is still loading`
without navigating. A crashed tab gets the same treatment, since `Run.act` handles both tabs in one place and `open`
already goes on in both. `abx back` keeps its rule: it goes to the history entry before the one Chrome marks current
(`Page.getNavigationHistory` `currentIndex`). During a pending link click or `open`, that entry is the page the tab
still shows, so `back` lands on the page before it. During a pending `back`, it is the page that back is going to.
DECISIONS.md records this choice.

**Out of scope.**
- The two held calls (about 30 s) that `open` and `back` still make before they navigate in a loading tab: the open
  issue about that wait (#335).
- Every other act (`click`, `type`, `hover`, `select`, `press`, `scroll`, `upload`): each needs the page, so "still
  loading" stays their answer.
- The 10 s wait for a pending back in the open PR for #171 (#234) and the line it should print (#236).

**Done when / proof.**
1. Unit, fake Chrome that holds page calls (`abx/tests/test_slow_page.py`): `back` in a tab whose pending navigation
   never commits exits 0 with `url=` of the history entry before the current one; red on main.
2. Unit: in that tab `back` sends `Emulation.setFocusEmulationEnabled` right after `Page.navigateToHistoryEntry`, as
   `open` does after `Page.navigate` (TELLS A12).
3. Unit (`abx/tests/test_hung_page.py`): `back` in a crashed tab with a previous page exits 0 with that page's `url=`.
4. Integration, real Chrome (`stealth-check/t_abx.py` check 261): `open` /a, `open` /b, `open` a page whose site never
   answers (exit 1 `still loading`), then `back` exits 0 with `url=` of /a.
5. Main vs branch through the CLI on a real Chrome: after a pending `open`, a pending link click, a pending `back` and
   a crash, main's `back` exits 1 and the branch's lands on the entry before the current one.
6. Full unit suite green; the tests-untouched diff shows only added lines.

**Tier.** small: one module (`abx/abx/cli.py`), no new CDP method, easy to undo.
