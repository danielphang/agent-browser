# POSTMORTEM — #104 scroll end check (PR #128), abandoned at the loop cap

**Result.** After three verify rounds a blocking finding remains (R3-V1). The PR is a draft and is not merged.

**What failed.** `SCROLLED_JS` cannot see inside a closed shadow root, so each fix wave inferred "still" from
indirect signals:
- r1 walked parentElement.
- rf1 guessed from custom-element names.
- rf2 required "hit element did not move on screen" together with "some scroller in the chain is at its end".

Every inference had a counter-example that printed a false `(at bottom)` while main reached the end:
- r1: open-root slot, closed root (`r1-verifier/repro/branch.txt`).
- r2: closed-root slot on a long document, closed root on a `<div>` (`r2-verifier/repro/branch.txt`).
- r3: closed root on a half-height `<div>` at the document end (`r3-verifier/repro/gap2-branch.txt`).

**Earliest stage at fault: design (INTENT.md).** The design chose "read the scroll chain under the pointer with
`elementFromPoint` in a page-script world" and did not ask what that world cannot see: closed shadow roots and frames.
Frames were handled as unmeasurable. Closed roots were not considered until verifier r1.

**What the gate let through.** The tier was *standard*, so there was no negative-case design note. The tests-first
stage used one document scroller page (`longlist.html`) and a fake Chrome. No test placed a scroller that page
scripts cannot see under the pointer.

**Rule that would have stopped it.** A feature that infers page state from a page-script read must list, before
code, every DOM structure that read cannot see (closed shadow roots, frames, cross-origin). For each one it must
name the measured fallback, not an inferred one, and give each a local test page. A third fix wave that only adds
another inference is a design failure: stop after the second.

**Next attempt (tier high, design note reviewed first).**
- Hit-test the pointer each screenful with `DOM.getNodeForLocation`. It is already allowlisted, already used in
  page.py, and it pierces closed shadow roots.
- Resolve the node into the abx isolated world and run the chain walk from it with `Runtime.callFunctionOn`. That
  adds about 3 CDP calls per screenful.
- Delete the `shifted`/`end` inference.
- Integration check 67 currently expects `?` for a closed root. It then becomes a measured `(at bottom)`, which is a
  ruled test change.
- Keep the r1, r2 and r3 verifier pages as integration modes (additions only).
- Also fix R3-S1: the bound in `test_stops_after_two_screenfuls_that_moved_nothing` should be
  `<= 2 * SCREEN + 1e-6`, ruled by that round's verifier.
- Short or scroll-locked pages should then measure exactly instead of printing `?`
  (`rf2-coder/repro/cost/branch.txt`).
