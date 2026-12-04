# Design review — issue #1 (settle on carousel pages), burn-down loop 2

Reviewer: fresh design reviewer. Branch `issue/1-settle-carousel` at c733ac6 (= origin).

## Decision: NOT ACCEPTED — no design note to review

The brief asks me to review `evidence/issues/1-*/design.md`. No such note exists, on the branch or on origin:

    $ find evidence/issues/1-* -name 'design*' -o -name 'POSTMORTEM*'   -> (no output)
    $ git log --oneline -1 origin/issue/1-settle-carousel                -> c733ac6 Gatekeeper report ...

`POSTMORTEM.md` is also absent. Burn-down rule (2) in SKILL.md says an issue whose last attempt failed on design
(three rounds failing on different cases, which is the case here) may be worked only as tier *high* with a
**reviewed negative-case design note before code**. With no note there is nothing that can be shown to cover the
failures below or to be no worse than main on each row, so no code round may start.

## What the note must cover (every failure seen so far, from the r1–r3 verifier verdicts)

Each row needs: page, what main does, what the design does, and why (the rule that decides it). "No worse than
main" is required on every row except the issue's own target rows.

| # | Page (r*-verifier/pages/) | main | attempts | source |
|---|---|---|---|---|
| 1 | carousel.html (issue proof: text swapped in place) | timeout 20 s | r1–r3 fixed (~2 s) | r3-verifier/settle_repro.jsonl |
| 2 | carousel-markup.html (slides swap markup, element count oscillates) | timeout | r1 still timeout (V2) | r1-verifier |
| 3 | stream.html (text streamed into one element) | waits, complete | r1 settled mid-stream (V1) | r1-verifier |
| 4 | stream-carousel.html (carousel + streaming answer) | timeout, answer complete | r2 settled mid-stream (R2-1, blocking) | r2-verifier |
| 5 | refilter.html (same-href SPA re-render, rows one by one) | 5.46 s, complete | r2 settled mid-render (R2-2, blocking) | r2-verifier |
| 6 | hidden-nodes.html / hidden-burst.html (invisible nodes appended) | 1.13 s | r2 timeout / 6.86 s (R2-3) | r2-verifier |
| 7 | clock-tenths.html, viewers.html (same-length text changing < 0.6 s) | 1.12 s | r3 timeout / 9.8–20 s (V3-1) | r3-verifier |
| 8 | dots.html, blink-loading.html (animated/blinking loading label) | waits for results (~5 s) | r1–r3 settle early (DECISIONS trade-off) | r1/r3-verifier |
| 9 | carousel-clock.html (carousel + 1 s countdown) | timeout | r3 timeout (V3-3, not a regression) | r3-verifier |

Rows 8 and 9 may stay as recorded trade-offs/out of scope, but the note must say so explicitly. The fake-clock
replays (`r2-verifier/fakeclock_repro.py`, `r3-verifier/fakeclock_repro.txt`) are the cheapest way for the note to
show each row before any code is written.

## Module fit (for whoever writes the note)

The settle logic lives in `Tab.settle` (abx/abx/). Every attempt so far changed only the stop rule there; the note
should keep it there and name any new CDP method (none should be needed — any new method is a DECISIONS.md +
TELLS.md entry and an allowlist change). The issue comment's suggested direction (settle when either main's
equal-length rule or the new rule holds) is untested and must be checked against rows 3–5, which main's rule alone
passes but row 4 shows a combined rule can still break.

## Next step

Write `design.md` (tier high) with the matrix above filled in, then a fresh design review. Until then: issue stays
open, PR #35 stays draft.
