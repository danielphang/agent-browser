Deferred from #62 / PR #97 (TELLS A12). Two open questions about `outerWidth/outerHeight = [0,0]` on a headful page. Both need a run on an **unlocked** screen. The #62 runs were all done with the screen locked (`com.apple.loginwindow`).

**1. Occluded but not minimised window, unlocked screen** (the open question from #62)
- What we saw: with the screen locked, every document created after the first one reported `[0,0]`. This held in every window state (foreground, background tab, minimised, covered by a second window). Because every page was hidden by the lock, occlusion cannot be told apart from the lock. Evidence: `evidence/issues/62-outer-zero-hidden/r1-coder/research.txt`, `r1-coder/screen-state.txt`.
- To run, on an unlocked screen, from the repo root (throwaway Chrome on 9348 and the local probe only):
  `uv run --project abx python evidence/issues/62-outer-zero-hidden/r1-coder/research_outer.py <outdir>`
- Also answer: does a later document loaded while **visible** get the real size back after a hidden one? This is untested, because the screen stayed locked (#62 review nit R3).

**2. Transient `[0,0]` on a visible page (A12 form b)**
- What we saw: in `evidence/issues/16-local-probes/r1-verifier/outer-integration-stale.txt` lines 1-2, the same document (probe pid `dc9ig9iq`) reports outer `[0,0]` with `visibilityState=visible`. 160 ms later it reports `[1200,1546]`. The "keep the window visible" mitigation does not cover this.
- To find out: how often this happens and how long it lasts on a freshly launched, visible window, and whether page scripts that run at first paint would see it. Use the local probe only.

Suggested fix: update the A12 row in `TELLS.md` and the #62 entry in `DECISIONS.md` with the results, and close this issue.

Labels: needs-user (needs an unlocked screen), stealth, unproven.

