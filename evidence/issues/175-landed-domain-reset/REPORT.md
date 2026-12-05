# #175 A normal status on another site no longer ends a 429'd site's backoff streak

Status: coder round 1 done; verifier and reviewer rounds pending.

## What changed

- `abx/abx/pace.py` `Pacer.response`: on a status other than 429/503 it pops only the streak of
  `landed_domain or domain`, the domain whose server answered, instead of both. For `back` or a click the paced
  domain is the page the act started on (after a 429, the error page), which answered nothing. Which domains a
  429/503 holds and escalates is unchanged (both, #13 R2-1). Code lines +3 -3 (the loop's `continue` branch moved
  out of the loop), plus the docstring.
- `DESIGN-abx.md` (Pacing, 429/503 bullet) and `abx/tests/CONTRACT.md` (`Pacer.response` row) describe the method as
  it behaves, `landed_domain` included. `DECISIONS.md` records the rule and its residual.
- Tests (093d37a): three FakeTime cases in `abx/tests/test_pace.py` (added lines only) and one changed CONTRACT.md
  row, for the r1 verifier to rule.

## Proof

| claim | main (8027dd3) | branch | evidence |
|---|---|---|---|
| Done-when: 429 on b.com, `response('b.com', 200, 'a.com')`, next 429 on b.com waits 240-288 s | 138.2 s (fail) | pass | `r1-coder/red.txt`, `r1-coder/proof.txt` |
| issue's click path: click a.com lands on b.com 429, back, click again | 130.1 s (fail) | pass | same |
| landed domain's own streak still ends on its 200 | pass | pass | same |
| existing same-domain reset test | pass | pass | `r1-coder/proof.txt` |
| fake-clock repro, both paths, `backoff` after the back | `{}`; 138.2 s / 130.1 s | `{'b.com': 1}`; 276.4 s / 252.4 s | `r1-coder/repro-main.txt`, `r1-coder/repro-branch.txt` |
| full unit suite | | 500 passed | `r1-coder/unit.txt` |
| no test line changed after the tests commit | | empty diff | `r1-coder/test-diff.txt` |

## Unproven / not-exercised

- `stealth-check/t_abx.py` was not run: lane A owns its ports. Pacing and backoff skip localhost and 127.0.0.1, so
  the local probe cannot reach this code. `pace.py` makes no CDP calls; the diff touches no launch or focus code.

## Decisions made without you

- An `open a.com` that redirects to b.com with 200 no longer ends a.com's streak (its redirect status is unreadable).
  This errs toward waiting longer, the direction TELLS D12 accepts (DECISIONS.md "#175").

## Gates

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-175-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run: both cases of test_a_normal_status_on_another_domain_keeps_the_streak fail on main's pace.py for the right reason (b.com's second 429 waits 138.2 s / 130.1 s, the first-429 range, instead of 240-288 s); the paired test_a_normal_status_ends_the_landed_domains_streak passes on main by design | pass | `r1-coder/red.txt` |
| unit suite green at e3f55bf (500 passed) | pass | `r1-coder/unit.txt` |
| tests-untouched: no line under abx/tests or t_abx.py changed after tests commit 093d37a (empty diff); the tests commit itself changes one CONTRACT.md row (Pacer.response) for the r1 verifier to rule (tests-commit.txt) | pass | `r1-coder/test-diff.txt` |
| issue proof: 429 on b.com, response('b.com', 200, 'a.com'), another 429 on b.com waits 240-288 s (open and click cases); the landed domain's own streak still ends; existing test_normal_response_resets_backoff passes unchanged | pass | `r1-coder/proof.txt` |
| main-vs-branch regression run, fake-clock repro.py (the issue's two paths, seed 0): main 140.3 s then 138.2 s / 130.1 s with backoff {} after the back (repro-main.txt, exit 1); branch 140.3 s then 276.4 s / 252.4 s with {'b.com': 1} kept (exit 0) | pass | `r1-coder/repro-branch.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports); unit tests only. Pacing and backoff skip localhost/127.0.0.1 (pace_skipped), so the local probe cannot reach Pacer.response's streak logic; pace.py makes no CDP calls and the diff touches no launch, focus or browser code, so no screen-state was recorded. |
