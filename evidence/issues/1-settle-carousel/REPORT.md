# Issue #1: settle times out on carousel pages (REPORT)

**Outcome: left open as a draft PR.** The final verifier gate (round 3) is `fail` and no reviewer ran. Three coder/verifier rounds used the full loop cap. No blocking finding survived. The remaining failure is a should-fix regression (V3-1), so the issue is not abandoned.

## What changed
- `abx/abx/page.py` `Tab.settle`: settle finishes once the document is complete and 2 polls in a row show no new `[href, visible-text length:hash, readyState]` key. Before, it waited for the same innerText length on 2 polls. The hash is computed in the existing isolated-world poll, so no CDP method was added.
- `abx/tests/test_settle.py`: 120 added lines, nothing deleted. `stealth-check/www/carousel.html` and an integration check were added in `stealth-check/t_abx.py`.
- `DECISIONS.md` (#1), `DESIGN-abx.md` and `skills/browser/SKILL.md` describe the new rule and its trade-offs.

## Proof (round 3, verifier)
| check | result | evidence file |
|---|---|---|
| Unit suite, 125 passed | pass | r3-verifier/pytest.txt |
| Tests only gain lines; test_allowlist.py unchanged | pass | r3-verifier/tests-diff.txt |
| No new CDP method | pass | r3-verifier/code-diff.txt |
| Integration: 42 PASS, including carousel open/click and slow.html | pass | r3-verifier/integration.txt |
| Issue page carousel.html: open 2.02 s / click 2.93 s (main 20.26 s / 10.84 s, settle: timeout) | pass | r3-verifier/settle_repro.jsonl |
| Two fast carousels: open 2.95 s / click 2.46 s (main 20.51 s / 10.69 s) | pass | r3-verifier/settle_repro.jsonl |
| r2 regressions fixed: stream-carousel waits for STREAM-COMPLETE (8.37 s); refilter waits for NEWDONE (5.49 s); hidden-nodes 1.13 s | pass | r3-verifier/settle_repro.jsonl |
| Hash cost on a 3 MB page: 1.16 s (main 1.16 s) | pass | r3-verifier/settle_repro.jsonl |
| **Same-length text changing faster than ~0.6 s: clock-tenths.html 20.21 s timeout (main 1.12 s); viewers.html 20.43 s (main 1.12 s)** | **fail** | r3-verifier/settle_repro.jsonl |
| Poll trace of that regression | fail | r3-verifier/settle_trace.txt |
| Fake-clock replay: tenths countdown never settles on the branch (main 0.93 s); random counter 14.88 s (main 0.93 s) | fail | r3-verifier/fakeclock_repro.txt |
| No throwaway Chrome left; port 9222 never used | pass | r3-verifier/leftover-chrome.txt |

All gates are in `gates.txt`. r1 and r2 verifier results were `fail` (see r1-verifier/, r2-verifier/), and round 3 fixed those failures.

## Unproven / not exercised
- Integration focus checks (3): the screen was locked during the runs, so they did not run (r3-verifier/integration.txt).
- Real site (baylandsgolflinks.com): real sites were not allowed in this loop, so an acceptance run is still needed.
- Code review: the reviewer stage did not run, so there is no reviewer gate.

## Deferred should-fix
- **V3-1 (regression):** on pages whose visible text keeps the same length but changes faster than every ~0.6 s without repeating (a tenths countdown, a random "N viewing" counter, a fixed-format price ticker), the branch waits out the timeout. Main settled these in ~1.1 s. The verifier suggested a fix it did not test: also count a poll as calm when main's rule holds (same `[href, text length, readyState]` as the previous poll), so settle finishes when either rule holds. If that is rejected, record it as trade-off (3) in DECISIONS #1.
- Nits: V3-2, a blinking "Loading" line settles early (the same family as trade-off 1); V3-3, a carousel plus a countdown still times out, the same as on main. V3-3 is filed as a new issue.

## Decisions made without the user
- Visible text is compared as `length:hash` per settle, and element count is dropped (DECISIONS.md #1, "Settle tolerates rotating text").
- Accepted trade-offs: an animated loading text settles early, and a carousel page misses late one-batch results (DECISIONS #1).
- The gatekeeper did not merge, because the verifier gate failed and the loop cap is reached. The PR stays as a draft so you can decide on V3-1.
