# Issue #78 — a cross-site click onto a 429 must not put the source site on its own escalating hold

**Goal.** When an act paced on site A (a search page, or the URL given to `open`) lands on site B that answers
429/503, only B gets a backoff streak. A is held no longer than B (so retrying from A cannot reach B's server early:
the R2-1 purpose from #13 stays), but A's hold never escalates on its own, and the printed `backoff:` line shows B's
wait. `abx/tests/CONTRACT.md` and `DESIGN-abx.md` describe `Pacer.response` as the code has it (R3-2).
Carried nit R3-3: status 0 ("unknown", e.g. a timed-out read or a file: page) no longer ends a domain's 429 streak.

**Out of scope.** R2V2 (`back` onto a bfcache'd 429 page counts again): left as is, deliberately — telling a bfcache
restore from a real refetch needs more code or the Network domain, and skipping it would risk an early retry
(reasoning in `evidence/issues/13-retry-after-backoff/r3-coder/verdict.json`). No new CDP method, no change to the
backoff durations, no browser-behaviour change outside `pacing.json` bookkeeping.

**Done when / proof.**
- Unit test: two clicks from `search.test` landing on `busy0.test` and `busy1.test` (both 429) leave `search.test`
  with no streak, held no longer than the landed site, and the line prints the landed site's wait
  (`abx/tests/test_status.py`). Plus `test_pace.py` cases for the `Pacer.response` rule and the status-0 nit.
- Red run before the fix (`r1-coder/red.txt`), green full unit suite after (`r1-coder/unit.txt`), tests diff since the
  tests commit (`r1-coder/tests-diff.txt`), and the #13 reviewer's repro script re-run on the fix
  (`r1-coder/click-holds-origin-after.txt`).
- `grep` showing CONTRACT.md / DESIGN-abx.md match `def response` (`r1-coder/doc-match.txt`).

**Tier.** small (one module, `pace.py`, plus docs; easy to undo). Integration (`t_abx.py`) is not run by this lane:
the change is pacing bookkeeping only, localhost is exempt from pacing, so the local probe cannot exercise it anyway.

**Test change to flag.** Two existing #13 tests assert that the act domain gets its own streak
(`{"a.test": 1, "b.test": 1}`, `{"busy.test": 1, "ok.test": 1}`), which is exactly the R3-1 behaviour this issue
removes. The tests commit changes those two assertions to "only the landed domain has a streak; the act domain is
still held at least as long". The hold assertion of R2-1 is kept unchanged. This needs the verifier's ruling in
DECISIONS.md.
