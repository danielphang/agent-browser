# Issue #13: back off a domain after HTTP 429/503

Closes #13

## What changed
- `abx/abx/pace.py`: `Pacer.response(domain, status, landed_domain=None)`. A 429/503 holds the domain for 120 s × 2^(n−1)
  for the n-th 429/503 in a row there, capped at 30 min, plus 0–20 % jitter. The hold is saved per domain in
  `pacing.json`. Any other status resets n. Since the R2-1 fix, when the act was on one domain and landed on another
  (a redirect or a cross-domain click), both domains are held. `Pacer.before` prints `paced: waiting Ns`
  **before** it sleeps. localhost and `ABX_PACE=0` never wait.
- `abx/abx/cli.py` / `page.py`: when an act loads a new document, abx reads `responseStatus` from the navigation
  timing entry in its isolated world. The challenge check runs first. A 429/503 prints
  `backoff: HTTP 429 from <site>; the next act there waits Ns`. Other error statuses print `HTTP 404` etc.
  Chrome's own error page (an empty-body 429/503, or a load that failed) is handled too: its status is read, the
  history entry gives the URL that was tried, and abx prints `load failed: ERR_…`. The action log gains `status`.
- No new CDP method. The only method the PR adds is `Page.getNavigationHistory`, which was already on the allowlist.
  `Retry-After` cannot be read without the Network domain, so the backoff is a conservative estimate. TELLS D12 is
  marked *partial*, and the reasons are recorded in DECISIONS.md.
- Docs: `skills/browser/SKILL.md` (the backoff and load-failed lines), DESIGN-abx.md, CONTRACT.md, TELLS.md, DECISIONS.md.
- Tests: `test_pace.py` (+85 lines) and the new `test_status.py` (+173 lines). The integration test `t_abx.py` adds
  the two "429:" checks.

## Proof
| check | result | evidence file |
|---|---|---|
| Red run before the implementation (the new tests fail) | pass | `r1-coder/red.txt` |
| Spike: `responseStatus` 429/200 can be read in the isolated world | pass | `r1-coder/spike.txt` |
| Unit suite on the final code (f18fb39 = head): 160 passed | pass | `rf2-verifier/unit.txt` |
| Integration on the final code: `abx open` on a [::1] server answering 429 prints the backoff, logs status 429 and holds the domain for 134 s | pass | `rf2-verifier/integration.txt` (line 39) |
| Integration: the next `abx open` there is still waiting at 6 s (`paced: waiting 133.7s`), and the server saw only `/first` | pass | `rf2-verifier/integration.txt` (line 40) |
| Issue proof on a throwaway Chrome (port 9362) with a local server sending 429 + `Retry-After: 120`: backoff 143 s, next open waits and sends nothing for 8 s | pass | `r3-verifier/e2e-r3.txt` (P1) |
| A second 429 in a row doubles the wait, a 200 clears it, and 503 also backs off | pass | `r1-verifier/e2e.txt` (S2, S5) |
| A click (including target=_blank) that lands on a 429 backs off that site | pass | `r1-verifier/e2e.txt` (S3, S4) |
| Empty-body 429/503 (Chrome error page) backs off the right domain; this failed in r1 and was fixed in round 2 | pass | `r2-verifier/e2e-empty-click.txt`, `r2-verifier/e2e.txt` |
| A load failure prints `load failed: ERR_…` (refused, DNS, form POST, new tab, back) | pass | `r3-verifier/e2e-r3.txt` (V1, V3–V8) |
| A 302 to another origin that answers 429 still backs off | pass | `r3-verifier/e2e-r3.txt` (V6) |
| Acts that do not navigate do not count the same 429 again | pass | `r3-verifier/e2e-r3-V9.txt` |
| RV1: a 429 after the url read timed out holds the real site (not ''); mutation test | pass | `rf1-verifier/repro-after.txt`, `rf1-verifier/mutation.txt` |
| R2-1: a 429 after a redirect holds the requested domain too; mutation test | pass | `rf2-verifier/repro-after.txt`, `rf2-verifier/mutation.txt` |
| No baseline test changed since the tests commit 184b4b5; the only change is lines added to `test_status.py` | pass | `r3-review/test-diff.txt` |
| No new or forbidden CDP method | pass | `r3-review/cdp-methods.txt` |
| Gates for every verdict | see file | `gates.txt` |
| Unit suite on the branch after the rebase | see file | `rebased-tests.txt` |

## Unproven / not-exercised
- The 3 integration focus checks (launch restore, no focus steal, restore after a new-tab click) were not exercised
  in any round because the screen was locked (`rf2-verifier/integration.txt`, `r3-verifier/frontmost.txt`).
- A real-Chrome redirect to a paced (non-localhost) domain was not exercised, because localhost is exempt from pacing
  and real sites are out of bounds. It is covered by fakes through `Run.check_status` (`rf2-verifier/repro-after.txt`).
- The RV1 timing in real Chrome (the url cannot be read for 5 s, then a 429 arrives) is covered only by fakes and
  a mutation test.
- No acceptance run on a real site (none in this loop). Retry-After itself is never read (by design, D12 is partial).
- Review round 3 did not re-run integration, but no code changed after `rf2-verifier` (`r3-review/code-since-rf2.txt`).

## Deferred should-fix items (a follow-up issue was proposed but not yet filed)
- **R3-1** (`r3-review/click-holds-origin-repro.txt`): since the R2-1 fix, the act's domain gets its own 429 streak.
  Two clicks from search.test to two different 429 sites hold search.test for 253 s, and this can grow to 30 min.
  The backoff line can also print the act domain's longer wait. Suggested fix: keep a streak only for the landed
  domain, and set `next[act] = max(next[act], next[landed])`.
- **R3-2** (`r3-review/doc-drift.txt`): CONTRACT.md:34 and DESIGN-abx.md:117 still describe `Pacer.response(domain, status)`.
- Nits: R3-3/R2-2 (status 0 resets the streak) and R2V2 (`back` onto a 429 page restored from bfcache counts again).

## Decisions made without the user
- The backoff is 120 s, doubling, with a 30 min cap, because Retry-After cannot be read (DECISIONS.md, #13).
- Challenge pages (often 403/503) go to the challenge handoff, not the backoff.
- `paced: waited` became `paced: waiting`, so the wait is announced before the sleep.
- Both the act domain and the landed domain are held on a 429 after a redirect (R2-1).
- The PR was merged with R3-1 and R3-2 deferred after the review loop cap (DECISIONS.md). Both err toward waiting
  longer, not toward an early retry.
