# #62 — hidden/occluded headful pages report outerWidth/outerHeight = 0

**Goal.** Record the `outer = [0,0]` behaviour as a tell in `TELLS.md` (it reads as headless, A4, and is caused by
the page being hidden, A10), and measure, with the local probe page and a throwaway Chrome only, in which window
states a headful page reports `outerWidth/outerHeight = 0`: fresh load, plain reloads, a background tab, a minimised
window, and a window covered by another window (occluded but not minimised).

**Out of scope.** Any abx code change (abx does not read or set window size; a mitigation, if one is needed, is a
separate design decision). No real website, no port 9222 / `~/.agent-chrome`, no everyday Chrome. No change to
`t_abx.py` checks.

**Done when / proof.**
- `TELLS.md` has a row for the tell (A4/A10 cross-referenced), citing the evidence files.
- `r1-coder/research.txt`: a raw run of `research_outer.py` (throwaway Chrome, `stealth-check/www/index.html`) that
  samples `[outerWidth, outerHeight]`, `[innerWidth, innerHeight]`, `visibilityState`, `hasFocus()` per condition,
  with `screen-state.txt` beside it.
- The issue's open question ("does an occluded but unminimised window on an **unlocked** screen report 0?") is
  answered from that run only if the screen was unlocked. If it was locked (`com.apple.loginwindow`), the occlusion
  row is `not-exercised` and a `needs-user` follow-up names the one command to run on an unlocked screen.

**Tier.** small (docs + a research script in the evidence folder; no production code, no new CDP method in abx).
Docs-only change → no tests commit; proof is the diff plus the research run.
