# Design review: issue #1 (settle on carousel pages), burn-down loop 3

Reviewer: a fresh design reviewer. It reviewed `design.md` at be0dd3d on branch `issue/1-settle-carousel`. main is
`origin/main` c7fe6a6.

Evidence is in `r4-design-review/`. The reviewer re-ran the designer's replay itself and did not take the
designer's outputs on trust.

## Decision: ACCEPTED, with three amendments the next round must carry (A1–A3 below)

The design is **main's settle rule unchanged, OR "this full poll `[href, length, readyState, hash]` was already seen
in this settle"**. It:

- covers every failure seen so far;
- is at or better than main on every row except the row-8 class;
- shows a warning line on every row-8 run;
- stays inside `Tab.settle` plus one print in `cli.py`, with no new CDP method.

### Why it is accepted

1. **The matrix covers every failure from r1 to r3.** Each verifier finding maps to a row:

   | Finding | Page | Row |
   |---|---|---|
   | V1 | stream | 3 |
   | V2 | carousel-markup | 2 |
   | V3 | dots | 8a |
   | R2-1 | stream-carousel | 4 |
   | R2-2 | refilter | 5 |
   | R2-3 | hidden-nodes, hidden-burst | 6 |
   | R2-4 | dots | 8a |
   | V3-1 | clock-tenths, viewers | 7 |
   | V3-2 | blink-loading | 8b |
   | V3-3 | carousel-clock | 9 |

   - Trade-off 2 (carousel-spa) is row 8c.
   - V4 is only a note about the test harness.
   - The r3-verifier pages `big-static` and `clock-heavy` showed no failure: main 1.16 s / 1.11 s, branch
     1.16 s / 1.14 s (`r3-verifier/settle_repro.txt`). The design's poll is r3's poll, so they need no row.
2. **The matrix numbers reproduce.**
   - `replay_main.txt` and `replay_proto.txt` match `r4-designer/matrix_{main,proto}.txt` line for line.
   - The differential test over 5000 random sequences gives `later=0` and `mismatches=0`.
   - The branch's 125 unit tests, which include every r1–r3 settle test, pass against the prototype
     (`proto_pytest.txt`).
3. **Property 1 (never later than main) holds by construction, not by tuning.**
   - `calm` gets +1 whenever `same` does, so `calm >= same` at every poll.
   - The finish condition is the same apart from that counter.
   - I checked the induction against main's code (`main_settle.txt`). Every row where main settles fast therefore
     cannot regress: rows 3, 5, 6, 7, slow and static. This is the class all three earlier rounds broke, because
     each of them *replaced* main's comparison.
4. **Row 8 is the only row worse than main. It cannot be avoided, the loop-2 review allowed it, and it is no longer
   silent.**
   - Before the results arrive, dots and blink-loading produce the same poll sequence as the issue's carousel: a
     few states cycling on a complete document. Any rule that settles row 1 settles them too.
   - A minimum dwell only moves the threshold, and it costs the issue's ~1–2 s target.
   - A network signal would need a new CDP domain, which is a stealth decision outside this issue.
   - main's own behaviour here is accidental. An equal-width spinner settles on main at 0.93 s with no results.
   - The design returns `"cycling"` exactly when it stops earlier than main (mismatches=0), so the agent is told
     every time and has `abx wait --text` as the backstop. This is how it differs from r1–r3, which settled these
     pages silently.
   - The brief's "no worse than main on every row" is met everywhere else. Row 8 is accepted as the recorded
     trade-off. That acceptance is a decision made without the user and has to appear under that heading in
     DECISIONS #1 and in the PR.
5. **It fits the module boundaries.**
   - The rule stays in `Tab.settle`.
   - The poll is still one isolated-world `Runtime.evaluate`.
   - The allowlist is unchanged, and `TELLS.md` needs no entry.
   - `cli.py` `Session.settle` is the only caller (`main_settle.txt`), and `"cycling"` is truthy, so the existing
     `if not` keeps working.
   - The size is about the same as r3.

## Amendments (required; the coder and test writer apply them, and the design itself does not change)

- **A1 (should-fix, matrix gap): add a row 4b, "stream-carousel with a stall".** The row-4 text says "Rule 2
  cannot fire while the answer grows". That is true only while the answer grows on every poll.
  - If the stream stalls for about one carousel cycle (≥ ~1 s), the combined states repeat. The design then settles
    mid-stream: `cycling` at 3.1 s with `Answer: w1 … w10`, where main times out at 20.15 s with STREAM-COMPLETE
    present (`stall_replay.txt`, `stall_replay.py`).
  - This is R2-1's symptom (partial content), now flagged instead of silent, so it belongs to the row-8 class.
  - DECISIONS #1 and `SKILL.md` must say "a pause in loading on a page with a carousel" as well as "loading
    animation".
  - Add a fake-clock test asserting this case returns `"cycling"`, never `True`. The verifier then reads it as the
    recorded trade-off, not as a new regression.
- **A2 (nit, Property 2 exactness): keep main's no-body value of `-1`.**
  - main polls `document.body ? document.body.innerText.length : -1`. The proposed `SETTLE_JS` gives `0` when there
    is no body, so a change from no body to an empty body reads as "same" in the design but not in main.
  - In that one case the design can return `True` one poll earlier than main, which breaks "`True` = exactly main's
    poll".
  - Fix: make the no-body length `-1`, for example with `document.body ? … : null` mapped to `-1`, so `cur[:3]` is
    main's poll exactly, as the note claims.
- **A3 (nit, row 9): the gatekeeper files a follow-up.** Title: "settle: carousel plus ticking clock still times
  out (was #36)". #36 was closed as a duplicate of #1, so without a follow-up it is tracked nowhere.

The note's verification plan stands. The r4 verifier must still check the real-Chrome rows (not exercised here) and
must rule on the `ALL_CHECKS` re-index in `t_abx.py` (test-change rule).

---

## Previous review (loop 2, f096577): NOT ACCEPTED, because there was no design note

### Decision: NOT ACCEPTED — no design note to review

The brief asks me to review `evidence/issues/1-*/design.md`. No such note exists, on the branch or on origin:

    $ find evidence/issues/1-* -name 'design*' -o -name 'POSTMORTEM*'   -> (no output)
    $ git log --oneline -1 origin/issue/1-settle-carousel                -> c733ac6 Gatekeeper report ...

`POSTMORTEM.md` is also absent. Burn-down rule (2) in SKILL.md says an issue whose last attempt failed on design
(three rounds failing on different cases, which is the case here) may be worked only as tier *high* with a
**reviewed negative-case design note before code**. With no note there is nothing that can be shown to cover the
failures below or to be no worse than main on each row, so no code round may start.

### What the note must cover (every failure seen so far, from the r1–r3 verifier verdicts)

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

### Module fit (for whoever writes the note)

The settle logic lives in `Tab.settle` (abx/abx/). Every attempt so far changed only the stop rule there; the note
should keep it there and name any new CDP method (none should be needed — any new method is a DECISIONS.md +
TELLS.md entry and an allowlist change). The issue comment's suggested direction (settle when either main's
equal-length rule or the new rule holds) is untested and must be checked against rows 3–5, which main's rule alone
passes but row 4 shows a combined rule can still break.

### Next step

Write `design.md` (tier high) with the matrix above filled in, then a fresh design review. Until then: issue stays
open, PR #35 stays draft.
