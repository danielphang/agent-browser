# #334: `abx back` while a page is still loading

**Goal.** `abx back` started while Chrome holds the tab for a pending navigation goes back and prints the page it
lands on, with exit 0. Today it makes two held calls (about 30 s) and exits 1 `error: the page is still loading`
without navigating. `abx back` keeps the meaning of Chrome's Back button: it goes to the history entry before the one
Chrome marks current (`Page.getNavigationHistory` `currentIndex`). During a pending link click or `open`, that entry
is the page the tab still shows, so `back` lands on the page before it. During a pending `back`, it is the page that
back is going to. DECISIONS.md records this choice.

**Out of scope.**
- The two held calls (about 30 s) that `open` and `back` still make before they navigate in a loading tab: open issue
  #335.
- Every other act (`click`, `type`, `hover`, `select`, `press`, `scroll`, `upload`): each needs the page, so "still
  loading" stays their answer.
- The 10 s wait for a pending back in the open PR for #171 (#234) and the line it should print (#236).

**Done when / proof.**
1. Unit, fake Chrome that holds page calls (`abx/tests/test_slow_page.py`): `back` in a tab whose pending navigation
   never commits exits 0 with `url=` of the history entry before the current one; red on main.
2. Unit: in that tab `back` sends `Emulation.setFocusEmulationEnabled` right after `Page.navigateToHistoryEntry`, as
   `open` does after `Page.navigate` (TELLS A12).
3. Integration, real Chrome (`stealth-check/t_abx.py`): `open` /a, `open` /b, `open` a page whose site never answers
   (exit 1 `still loading`), then `back` exits 0 with `url=` of /a; main exits 1 there.
4. Full unit suite green; the tests-untouched diff shows only added lines.

**Tier.** small: one module (`abx/abx/cli.py`), no new CDP method, easy to undo.
