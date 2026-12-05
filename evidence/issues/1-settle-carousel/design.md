# Design note: issue #1, settle on carousel pages (tier high, burn-down loop 3)

Designer: fresh agent, loop 3. Branch `issue/1-settle-carousel` at f096577. main is `origin/main` c7fe6a6.
This note answers `design-review.md`: the approach, then a negative-case matrix with one row for every page class
rounds r1–r3 failed on, plus the recorded trade-offs. It is written before any code. A fresh design reviewer decides
whether it is accepted.

Evidence for every number below is in `r4-designer/`:

- `matrix_replay.py` replays each page's visible text (copied from the page's own script) against `Tab.settle` on
  a fake clock. The poll answers in whatever shape that implementation expects, so main, the r3 branch and the
  prototype all see the same text sequence. It also runs a **differential check**: 5000 random poll sequences made
  of repeats, tickers and new text, comparing each implementation's settle time with main's rule recomputed.
- `matrix_main.txt`, `matrix_r3_branch.txt` and `matrix_proto.txt` hold the outputs.
- `prototype.diff` is the scratch prototype of the settle below, applied to a copy of the branch. It is evidence,
  not the coder's code.
- `proto_pytest.txt` shows the branch's whole unit suite (125 tests, including every r1–r3 `test_settle.py` test)
  passing against the prototype.

## Why three rounds failed

Each round **replaced** main's stop rule ("same `[href, innerText.length, readyState]` on 2 polls in a row"):

- r1 used element count.
- r2 used high-water marks of length and count.
- r3 used "no `[href, length:hash, readyState]` this settle has not seen".

Every replacement fixed the carousel but lost a page class that main's rule happened to handle:

- streams in one element (r1)
- same-href re-renders and invisible nodes (r2)
- same-length fast tickers (r3, V3-1)

Each fix wave patched the last class and broke another. The fix is to stop replacing the rule and **only add to
it**.

## Approach: main's rule OR "seen before in this settle"

A poll is **calm** when either of these holds:

1. **Main's rule, unchanged:** `[href, text length, readyState]` equals the previous poll's.
2. **Repeat:** `[href, text length, readyState, text hash]` equals any earlier poll in this settle. This is a
   carousel, which only cycles through text it has already shown.

Settle is done after 2 calm polls in a row on a complete document. The `nav_s` handling, the `max_s` timeout, and
the mid-navigation reset (`None` poll resets all state) all stay exactly as on main.

**Property 1, never later than main.** At every poll, the new calm-streak counter is ≥ main's `same` counter. The
proof is by induction:

- When main's counter increments, rule 1 holds, so the new counter increments too.
- When main's counter resets, the new counter is still ≥ 0.

The finish condition is the same (`>= 2`, `complete`, `nav_s`), so on any page where main settles at poll *k*, the
design settles at poll ≤ *k*. The differential check confirms this: `later=0` over 5000 sequences
(`matrix_proto.txt`). The r3 branch shows `later=798` on the same sequences (`matrix_r3_branch.txt`), which is
V3-1. Every "main settles fast" row (hidden nodes, tickers, clocks, static pages) is therefore at most main's time.

**Property 2, it differs from main only on a repeat, and says so.** The code keeps main's own `same` counter
unchanged next to the new `calm` counter. When settle finishes it returns `True` if `same >= 2`, meaning main's
rule alone would stop on this poll. Otherwise it returns `"cycling"`, and the CLI prints one line:

    settle: cycling text (carousel or loading animation); if content is missing, abx wait --text "<expected>"

Combined with Property 1, the two outcomes mean:

- `True`: main would have stopped on exactly this poll. The outcome is identical to main's.
- `"cycling"`: main would not have stopped yet. The page is settled earlier than on main, and the agent is told.

The differential check verifies this mechanically: "'cycling' returned exactly when settling earlier than main's
rule: mismatches=0" over 5000 sequences (`matrix_proto.txt`). In the matrix, the rows marked `settled+HINT` are
the carousel rows and row 8. Static pages, streams, tickers, refilter and slow.html end without the line.

Consequence for streams and re-renders (rows 3–5): while the text keeps changing to text never shown before, rule 2
cannot fire, so the design behaves exactly like main, coincidences included. The concern in `design-review.md` was
that "a combined rule can still break row 4". That holds for r2's combination, which used high-water marks and
replaced main's equality. It does not hold for this one: during the stream every poll's full text is new, so only
main's rule can make a poll calm.

## Specification (what the coder implements)

**`abx/abx/page.py`.**

- One poll constant, replacing `TEXT_SIG_JS`. It is evaluated in the existing isolated world with the same single
  `Runtime.evaluate` as today:

      (t => { let h = 0; for (let i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) | 0;
              return [location.href, t.length, document.readyState, h]; })(document.body ? document.body.innerText : '')

  Order is `[href, length, readyState, hash]`. `cur[:3]` is then main's poll exactly, and the existing
  `test_settle.py` fakes keep working: their 4th field (element count) acts as the hash (`proto_pytest.txt`).
- In `Tab.settle`, keep main's `prev` and `same` exactly as on main (they compare `cur[:3]`), and add a `calm`
  counter and a `seen` set of `tuple(cur)`. Then:
  - `same = same + 1 if cur[:3] == prev else 0` (main's rule).
  - `calm = calm + 1 if same or tuple(cur) in seen else 0`.
  - Finish on `calm >= 2` with main's other conditions unchanged.
  - Return `True if same >= 2 else "cycling"`, and `False` on timeout.
  - The `cur is None` path resets `prev`, `same`, `calm` and `seen`.
  - About 20 lines in total, the same size as r3. See `prototype.diff`.
- Docstring: the two rules, and the reason for each (#1, V3-1).

**`abx/abx/cli.py` `settle`.** `False` prints `settle: timeout` as now. `"cycling"` prints the line above. There
are no other callers (`git grep "settle(" origin/main -- abx/abx`: `cli.py` only).

**Docs.**

- `DESIGN-abx.md`, Settle bullet: the two rules and the `cycling` line.
- `DECISIONS.md` #1: rewrite it to this rule and the trade-offs below, and keep the "rejected on the way" list
  with r3 added.
- `skills/browser/SKILL.md`: one line saying what `settle: cycling …` means and what to do (`abx wait --text`
  when expected content is missing).

**Constraints honoured.**

- The stop rule stays in `Tab.settle`.
- No new CDP method. The allowlist is unchanged.
- There is no new tell: the poll is still one isolated-world `Runtime.evaluate` every 300 ms, and the hash loop is
  r3's, measured on a 3 MB page at 1.16 s, the same as main (`r3-verifier/settle_repro.jsonl`).
- Element count is not used, because invisible nodes are not content.

## Negative-case matrix

Columns:

- **main**: `origin/main` behaviour. The real-Chrome number comes from the cited verifier file. "fc" means the
  fake-clock replay (`matrix_main.txt`).
- **attempts**: what r1–r3 did.
- **design**: `matrix_proto.txt`.
- **vs main**: better, same, or worse.
- **why**: which rule decides the row.

| # | page (act) | main | attempts | design | vs main | why |
|---|---|---|---|---|---|---|
| 1 | carousel.html (open / click), the issue's target | timeout 20.26 s / 10.84 s (r3-verifier); fc 20.15 / 10.23 | r1–r3 fixed, ~2 s | 1.86 s / 1.86 s + `cycling` line | **better** | Slides repeat, so rule 2 applies. |
| 2 | carousel-markup.html, carousel-clone.html, two-carousels.html (open) | markup and two-carousels time out (fc 20.15); clone 0.93 (equal length) | r1 markup timeout (V2); r3 fixed | 1.55 s + line / 0.93 s / 4.03 s + line | **better / same / better** | Rule 2 (12 combined states for two carousels). Clone keeps the same length, so main's rule applies with no line. |
| 3 | stream.html (open), answer streamed into one element | fc 5.58 s, STREAM-COMPLETE present | r1 settled mid-stream (V1) | 5.58 s, marker present, no line | **same** | Text is new every poll, so rule 2 cannot fire and the design is identical to main. |
| 4 | stream-carousel.html (open), carousel plus stream (R2-1) | timeout 20.21 s, marker present (r2-verifier); fc 20.15 | r2 settled mid-stream (blocking) | 6.82 s, marker present, + line | **better** | Rule 2 cannot fire while the answer grows. It fires only after the stream stops and the carousel repeats. |
| 5 | refilter.html (click, same-href re-render, rows one by one) (R2-2) | 5.46 s, NEWDONE present (r2-verifier); fc 4.65 | r2 settled mid-render (blocking) | 4.65 s, NEWDONE present, no line | **same** | Old rows are never shown again and partial lists are new, so only main's rule applies. |
| 6 | hidden-nodes.html, hidden-burst.html (invisible nodes appended) (R2-3) | 1.13 s (r2-verifier); fc 0.93 | r2 timeout / 6.86 s | 0.93 s / 0.93 s, no line | **same** | innerText is unchanged, so main's rule applies. Element count is not polled. |
| 7 | clock-tenths.html, viewers.html, clock-sec.html (same-length text changing) (V3-1) | 1.12 s (r3-verifier); fc 0.93 | r3 timeout / 9.8–20 s | 0.93 s for each, no line | **same** | Length is unchanged, so main's rule applies (Property 1). |
| 8a | dots.html (open), "Searching." animated for 4 s, then results | fc 4.65 s, RESULT-READY present | r1–r3 settle early (trade-off 1) | 1.86 s, results **absent**, + `cycling` line | **worse on content, flagged** | See "Row 8" below. |
| 8b | blink-loading.html (open), label blinks for 4 s, then results | ~5 s (r3-verifier); fc 4.65 s, results present | r3 early (V3-2) | 1.24 s, results **absent**, + line | **worse on content, flagged** | Same as 8a. |
| 8c | carousel-spa.html (click), carousel plus results in one batch at 2.5 s | timeout 10 s, results present by luck of the timeout; fc 10.23 | r2/r3 early (trade-off 2) | 1.55 s, results **absent**, + line | **faster, worse on content, flagged** | Same as 8a. Without the carousel, main also settles at 0.93 s and misses them. |
| 9 | carousel-clock.html (open), carousel plus 1 s countdown | timeout 20.26 s (r3-verifier); fc 20.15 | r3 timeout (V3-3, #36) | timeout 20.15 s | **same** | The text is new every second and its length changes, so neither rule applies. Out of scope (below). |
| – | slow.html (open), progressive render | fc 3.41 s, "Slow ready" present | all rounds pass | 3.41 s, present, no line | **same** | Rows are new every poll, so main's rule applies. |
| – | static page | 0.93 s | all rounds pass | 0.93 s, no line | **same** | Main's rule applies. |

### Row 8: where "never worse than main" cannot hold, and what the design does instead

On rows 8a–8c, main waits for the results only by accident: the loading text changes length on every poll.

- A spinner whose frames have equal length (`|/-\`), or a dots animation padded to a fixed width, settles on main
  at 0.93 s with no results.
- On 8c, main only "waits" because it never settles and runs out the 10 s timeout.

Before the results arrive, 8a and 8b produce **the same observable sequence as row 1**: a few text states cycling
in place on a complete document. No signal in the polled text can tell them apart, so any rule that fixes row 1
(the issue) must settle 8a and 8b early:

- A minimum dwell only moves the threshold. A loading state lasting longer than the dwell still fails.
- A "loading" text or ARIA heuristic is a new guess with its own false positives.
- Network idleness needs a new CDP domain, which is a recorded stealth decision and outside this issue.

The design therefore does not hide the difference. It returns `cycling`, and the agent sees
`settle: cycling text (carousel or loading animation); if content is missing, abx wait --text "<expected>"` on
exactly these rows and on the carousel rows, never on rows 3, 5, 6, 7 or static pages (Property 2). The agent's
backstop is unchanged: `abx wait --text`. **This is the one row class where the brief's "never worse than main"
does not hold. The reviewer has to accept it as the recorded trade-off (DECISIONS #1) or reject the design.** The
design-review allowed rows 8 and 9 to stay as recorded trade-offs or out of scope. The new part is that the
trade-off is now reported to the agent instead of being silent.

### Row 9: out of scope, equal to main

A carousel combined with a ticking clock never repeats a full text, and its length swings with each slide, so it
still times out exactly as on main. #36 asked for it and was closed as a duplicate of #1 (NOT_PLANNED, loop-3
triage). Fixing it needs a per-region or per-line comparison (for example, each line either keeps its length or
was seen before). That is a fourth heuristic, and its payload grows with the page's line count. It is not needed
for the issue's proof, and it can be added later on top of this rule without changing it. The gatekeeper should
file a follow-up ("settle: carousel plus ticking clock still times out (was #36)") citing this row, rather than
widen this PR.

### Other risks

- **Hash collision**: a 32-bit hash with fewer than 70 keys per settle means a false repeat is about 1e-6 per
  settle. A collision can only end a settle early with the `cycling` line shown.
- **Line noise**: on a carousel page every act prints the `cycling` line, one short line per act. Accepted, because
  it is what makes row 8 visible.
- **A loading page that returns to a seen state**: for example, a list cleared and re-rendered with identical
  content. A repeat of the *final* content settles with that content present, so nothing is lost. A repeat of an
  intermediate state that was seen earlier in the same settle is the row-8 class and is flagged.

## Tests the next round must add (test writer, added lines only)

Fake clock in `abx/tests/test_settle.py`, using the existing `run_settle` helper with the poll shape
`[href, length, readyState, hash]`:

1. V3-1 rows: a tenths countdown (same length, new hash every 100 ms) and a random 3-digit counter (new value
   every 500 ms) both settle in ≤ 1.0 s and return `True`, not `"cycling"`. Both fail on the r3 branch.
2. Row 8: the dots and blink sequences settle and return `"cycling"`. The 8c sequence (carousel plus a batch at
   2.5 s, `nav_s=1.5`) returns `"cycling"`.
3. Rows 3, 5, 6 and static: the return is exactly `True`, never `"cycling"`.
4. A differential property test: 2000 seeded random sequences, each run through `Tab.settle` and through a
   reference copy of main's rule (written in the test). Assert two things: (a) settle is never later than the
   reference, and (b) the return is `"cycling"` exactly when settle stops earlier than the reference. This pins
   Properties 1 and 2 mechanically.
5. A `cli` test: `"cycling"` prints the line and `False` still prints `settle: timeout`, so a `cycling` result
   never also prints `timeout`.

Integration (`stealth-check/t_abx.py`, added lines only):

- New local page `stealth-check/www/ticker.html` (a tenths countdown) opens in < 4 s with no `settle:` line.
- The existing carousel check also asserts the `settle: cycling` line on open.

The r1–r3 tests in `test_settle.py` stay as they are. All of them pass against the prototype
(`proto_pytest.txt`).

## Branch plan

`issue/1-settle-carousel` is based on 8491e01, and main (c7fe6a6) is far ahead. The coder:

1. Rebases the branch onto `origin/main`, keeping the r1–r3 test commits.
2. Replaces r3's settle body with the one specified above.
3. Pushes with `--force-with-lease`.

Expected conflicts are in `DECISIONS.md`, `DESIGN-abx.md`, `SKILL.md` and `stealth-check/t_abx.py`. In
`t_abx.py`, the branch's carousel check uses `ALL_CHECKS[43]`, and main's list has grown (main uses
`ALL_CHECKS[49]`). The carousel entry has to be appended to main's list, and its index changed to match. That
changes a test line, so the round's verifier must rule on it in `DECISIONS.md` (test-change rule).

## Verification plan (for the r4 verifier)

1. Real throwaway Chrome. Run `r3-verifier/settle_repro.py` against main and the branch on every page in the
   matrix. That is the r1/r2/r3 `pages/` plus the new `ticker.html`.
2. Accept the branch only if **every row is at or under main's time**. The exceptions are rows 8a–8c, which must
   show the `cycling` line, and on rows 3–5 the completion marker must be present.
3. Re-run `r4-designer/matrix_replay.py` against the branch. It must show the differential result `later=0`.
