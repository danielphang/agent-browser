# POSTMORTEM: #7 `abx hover <eN>` (left open as a draft at the loop cap)

**State.** PR #45 stays a draft on `issue/7-hover` (HEAD 91dc0e1 before this gatekeeper commit). Three verify rounds
ran in burn-down loop 1; each failed on a different case. Burn-down loop 2 reached its cap before a carry-over round
ran for #7, so the last verifier verdict is still `r3-verifier/verdict.json` (gate `fail`), and no reviewer ever read
the diff. Not abandoned: no `blocking` finding is open, and the remaining fix (R3V1) is small and already specified.

**Why it did not merge.** Merge rule (1) fails: the last verifier verdict has a failed check (hover on an element whose
own hover overlay covers it exits 1 `covered by button` 4/4 while the overlay did open; `r3-verifier/overlay-head.txt`;
same scenario `ok` 4/4 before r3, `r3-verifier/overlay-base371.txt`). Merge rule (2) fails: no reviewer verdict.

**Earliest stage at fault.** The r3 fix wave (`r3-coder`). It fixed R2V1 (silent misclick in nested flyouts) by
re-running the full hit test after the pointer move in `click_node`, and applied it to `hover` too (`press=False`),
where nothing is pressed and an element covering the target can be the very UI the hover was meant to open. Its own
unit test encoded that choice (`test_click_and_hover_refuse_when_target_gone_after_move[False]` expects
`covered by p`).

**What its gate let through.** The r3 coder gate passed on the unit suite, the R2V1 reproduction and the integration
run; none of them hover an element that reveals an overlay on itself. The r3 verifier caught it.

**Rule that would have stopped it.** A fix wave that changes a shared code path (here `click_node`, used by both click
and hover) must state, per caller, why the new check applies, and its unit test must not assert the new behaviour for
a caller the finding did not name. (Proposed for the retro, not applied: workflow rule changes go through the
Learning step.)

**Next step (carry-over, burn-down order 1).** One fresh-coder round: keep the post-move `cover()` only when
`press=True`; for hover check only that the target is still rendered (`STYLE_JS` → `hidden` when a menu closed).
The verifier of that round rules the change to the r3 test's `press=False` case. Then a narrowed re-verify (R3V1 +
regression run) and one reviewer round, then the merge rule. Out-of-scope follow-ups already filed: #46, #47.
