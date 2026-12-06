# #171 report: `abx back` to a slow page Chrome must fetch again: no defect on Chrome 158, check added

**Goal.** `abx back` reports the page it went back to. The issue (inferred from the code, not run) said that when the
previous page is not in the back/forward cache and loads slowly, settle stops on the page being left and the act
prints its `url=`.

**Result.** Chrome 158.0.8127.108 refutes the mechanism, so no abx code changes. While a cross-document navigation is
pending, Chrome holds protocol messages to the page. A `Runtime.evaluate` sent when `Page.navigateToHistoryEntry`
answered (5 ms) got its answer at 2.03 s, when the new page committed, and it was "Cannot find context"
(`r1-coder/pending-probe.jsonl`). settle's first poll therefore waits for the commit and never reads the old page.
Through the real CLI on main (826c34a, `r1-coder/repro-main.jsonl`), back printed the previous page's `url=` in every
run:

| case | runs | server GETs of the previous page | back took |
|---|---|---|---|
| slow (2 s) no-store page, next page sets a cookie (Chrome fetches it again) | 3/3 url=S | 2 | 3.2 s |
| cross-site: slow localhost page, then 127.0.0.1 (fetched again) | 3/3 url=S | 2 | 3.2 s |
| control: slow no-store page, next page sets no cookie (back/forward cache) | 3/3 url=S | 1 | 1.5 s |
| fast page (back/forward cache) | 3/3 url=S | 1 | 1.5 s |
| same-document back (`#hash`) | 3/3 url=S | 1 | 1.2 s |

Main was run as `git archive 826c34a abx` in a scratch dir (`r1-coder/repro-main-run.txt`). The same CLI run also
went back to a page answered after 17 s; see "Found along the way".

**What changed.** These are the issue's Done-when, as a standing check:
- `stealth-check/server.py` answers a URL holding `nostore` after 2 s with `Cache-Control: no-store`.
- `stealth-check/www/back.html` is the page. Its "Next page" sets a cookie, so Chrome evicts the no-store page from its
  back/forward cache and `back` fetches it again.
- `stealth-check/t_abx.py` checks that `back` prints `url=S` and that the server saw S twice.
- `DECISIONS.md` records why the issue's wait-until-moved fix is not shipped.

The tests are in f97a3a2 (additions only, `r1-coder/tests-diff.txt`). There is no abx or skill change
(`r1-coder/abx-diff.txt`).

**Decisions made without you.**
1. The issue's proposed fix is not shipped. It guards a state Chrome does not produce, so it would be dead code
   behind a passing test. The t_abx check fails if a later Chrome lets the old page answer.
2. The Done-when route was adapted. `no-store` alone is restored from the back/forward cache on Chrome 158 (1 GET), so
   the issue's check would pass without exercising anything. The next page's cookie makes Chrome fetch the page again
   (`r1-coder/probe-r0/README.txt`).
3. The issue closes through this PR, which carries the evidence and the check, not by a bare close, so an
   independent verifier reads the claim.

**Unproven / not exercised.** The focus checks did not run (screen locked, `r1-coder/screen-state.txt`). Only Chrome
158 was measured.

**Found along the way (not this PR).** A previous page slower than 15 s makes `back` exit 3 with "page not responding
(JS dialog open, or page hung)" after 15.6 s. The held read reaches `CDP.send`'s 15 s timeout (`repro-main.jsonl`,
17 s row). It is proposed as a new issue.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-171-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: commit f97a3a2 holds only tests (server.py `nostore` route, www/back.html, one t_abx.py check; 38 lines added, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| full unit suite (cd abx && uv run pytest -q) at f97a3a2: 596 passed | pass | `r1-coder/pytest.txt` |
| issue proof, real CLI on local pages: open back.html?nostore (2 s, no-store), click Next page, back prints url=S and the server saw S twice (Chrome fetched it again); t_abx.py check PASS at f97a3a2 (back 3.2 s, GETs=2), and on main via repro.py 3/3 same-site and 3/3 cross-site (repro-main.jsonl) | pass | `r1-coder/integration.txt` |
| tests-untouched diff: nothing under abx/tests or in stealth-check/t_abx.py changed after f97a3a2 | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at f97a3a2 (lane A, screen locked): 131 PASS, 0 FAIL, 5 not exercised | pass | `r1-coder/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines |
| main-vs-branch regression run | not-exercised | No abx or skill change on this branch (abx-diff.txt: empty for abx/ and skills/), so main and branch run the same abx code; repro-main.jsonl is the main run |
