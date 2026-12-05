Deferred from #62 / PR #97 (TELLS A12). Two open questions about `outerWidth/outerHeight = [0,0]` on a headful page. Both need a run on an **unlocked** screen. The #62 runs were all done with the screen locked (`com.apple.loginwindow`).

**1. Occluded but not minimised window, unlocked screen** (the open question from #62)
- What we saw: with the screen locked, every document created after the first one reported `[0,0]`. This held in every window state (foreground, background tab, minimised, covered by a second window). Because every page was hidden by the lock, occlusion cannot be told apart from the lock. Evidence: `evidence/issues/62-outer-zero-hidden/r1-coder/research.txt`, `r1-coder/screen-state.txt`.
- To run, on an unlocked screen, from the repo root (throwaway Chrome on 9348 and the local probe only):
  `uv run --project abx python evidence/issues/62-outer-zero-hidden/r1-coder/research_outer.py <outdir>`
- Also answer: does a later document loaded while **visible** get the real size back after a hidden one? This is untested, because the screen stayed locked (#62 review nit R3).

**2. Transient `[0,0]` on a visible page (A12 form b): only the duration is open**
- Answered from the saved logs (PR #97, `evidence/issues/62-outer-zero-hidden/r1-verifier/outer-zero-scan.txt`, `rf1-coder/repro-timing.txt`): across 116 saved `t_abx.py` probe logs, 35 of the 564 reads taken within 20 ms of document start (at 5-19 ms) read `[0,0]` with `visibilityState=visible`, in 31 runs on locked and unlocked screens. Every one had the real size at its next read (154-187 ms later, or about 1 s when that was the probe's next interval post); no read after 20 ms was 0. So frequency is known (about 6% of document-start reads) and it does not need an unlocked screen. `t_abx.py`'s A4 check reads only the latest row per page, so it never sees this form.
- Still open: how long within the first ~150 ms the `[0,0]` lasts. The probe reads at document start and next at 150 ms at the earliest, so it cannot tell. This item does not need an unlocked screen. A probe that polls `outerWidth` every few ms from document start would answer it (local probe only).

Suggested fix: update the A12 row in `TELLS.md` and the #62 entry in `DECISIONS.md` with the results, and close this issue.

Labels: needs-user (needs an unlocked screen), stealth, unproven.

