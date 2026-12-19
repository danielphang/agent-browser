# #140 report: only the cap can make an open in the caps check wait

## What changed
- `stealth-check/t_abx.py`: before each of its three opens on `[::1]`, `check_caps` removes `::1` from the `next`
  entries in `pacing.json`. The open gap is then zero, so only the 2/30s cap can make an open wait. The act history
  the cap counts and both checks' conditions stay. One line (the three opens) becomes a 5-line loop. The check's
  header comment and the `10c` section line drop the claim that two gaps always end inside 30 s.
- Tests first, in their own commit (0c754754): `abx/tests/test_it_caps.py` runs `check_caps` with `abx open` paced
  by the real `pace.Pacer` on a fake clock, every gap fixed. At 5 s and 26 s gaps both caps checks must pass. An abx
  that paces nothing must fail both.
- `DECISIONS.md`: the #140 entry. abx, `README.md`, `skills/browser/SKILL.md`, `TELLS.md` and the CDP allowlist are
  unchanged.

## Why it failed
Before an act, `Pacer.before` waits for the later of two times: the end of the previous act's open gap (log-normal,
median 5 s) and the moment the cap frees a slot. The check assumed the gaps end first. In the loop-3 mutation run for
the key-location fix (#72), cap2 waited 26.2 s for its gap, cap3 then waited 2.0 s for its own gap with no cap
logged, and the first caps check failed (`mutation-run.txt` lines 66-67 on branch `issue/72-probe-key-location` at
330d30a8). The same race failed the check under a 2/20s window while it was being built (#12). The issue's
`ABX_PACE=0` suggestion would turn the cap off as well: `Pacer.before` returns before it reads caps
(`test_pace.py::test_caps_skipped_where_pacing_is`).

## Proof (Done-when: both caps checks pass whatever open gaps pacing draws)
| claim | evidence |
|---|---|
| On main's harness the 26 s case fails: the first caps check prints `log=[('cap1', 0, None), ('cap2', 26.0, None), ('cap3', 26.0, None)]` while the server-side check passes, as in the key-location mutation run (#72) | `r1-coder/red.txt` |
| On the branch all three cases pass: at 5 s and 26 s gaps cap2 waits 0 s and cap3 waits 28.0 s under cap `2/30s`; with no pacing both checks fail | `r1-coder/green.txt` |
| The full unit suite passes (915) | `r1-coder/unit.txt` |
| Live on lane A2: cap2 waited 0 s with no cap, cap3 waited 27.698 s with cap `2/30s`, and the server saw `/cap3` 30.03 s after `/cap1`. The run: 230 PASS, 0 FAIL, 11 not exercised (screen lock), exit 0 | `r1-coder/integration.txt` |
| Among 429 caps lines recorded on main, cap2's wait has median 5.03 s, p99 12.39 s and max 19.81 s. The one line where the cap did not set cap3's wait comes from the 2/20s run while the check was built (#12) | `r1-coder/recorded-caps.txt`, `r1-coder/recorded_caps.py` |

## Unproven or not exercised
- Focus and frontmost checks: the screen was locked (`r1-coder/screen-state.txt`). The diff touches no launch or
  focus code.
- The changed `t_abx.py` lines after the tests commit (`r1-coder/tests-diff.txt`) await the r1 verifier's ruling.
- The integration run keeps its transcript, results, header log and focus samples. Its 9.8 MB probe log stays out of
  the commit, since neither caps check reads it.

## Rounds
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-140-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run (11 lines)", "tests diff after the tests commit 0c754754 (git diff 0c754754 -- abx/tests stealth-check/t_abx.py): abx/tests untouched; stealth-check/t_abx.py: the line that runs the three opens becomes a 5-line loop that drops ::1's next slot before each open, and 3 comment lines change (check_caps header comment, 10c section line)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 0c754754 adds abx/tests/test_it_caps.py alone. On main's harness the 26 s gap case fails for the reason the issue names: the first caps check prints FAIL with log=[('cap1', 0, None), ('cap2', 26.0, None), ('cap3', 26.0, None)] while the server-side check passes (first->third 54.0 s). The 5 s case and the no-pacing control behave on main as on the branch | pass | `r1-coder/red.txt` |
| main vs branch on the new tests: main's harness 1 failed, 2 passed (red.txt); the branch's harness 3 passed, with cap2 waiting 0 s and cap3 waiting 28.0 s under cap 2/30s at both 5 s and 26 s gaps, and the no-pacing control failing both caps checks | pass | `r1-coder/green.txt` |
| full unit suite (cd abx && uv run pytest -q) with the fix: 915 passed, exit 0 | pass | `r1-coder/unit.txt` |
| issue proof, live: integration t_abx.py at 9d44d9fa on lane A2 (CDP 9350, web 8871), screen locked, load 3.96 6.87 6.28: both caps checks PASS. cap2 waited 0 s with no cap, cap3 waited 27.698 s with cap 2/30s (stderr 'paced: waiting 27.7s (cap 2 per 30s on ::1)'), and the server saw /cap3 30.03 s after /cap1 | pass | `r1-coder/integration.txt` |
| integration t_abx.py at 9d44d9fa on lane A2: 230 PASS, 0 FAIL, 11 not exercised (all screen-lock), 788 INFO, exit 0. integration-run/ keeps the transcript, results, header log and focus samples; the 9.8 MB probe log is left out of the commit (the caps checks do not read it) | pass | `r1-coder/integration.txt` |
| focus and frontmost checks in the integration run (11 lines) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow; t_abx.py reports these 11 checks NOT-EXERCISED. The diff touches no launch or focus code |
| tests diff after the tests commit 0c754754 (git diff 0c754754 -- abx/tests stealth-check/t_abx.py): abx/tests untouched; stealth-check/t_abx.py: the line that runs the three opens becomes a 5-line loop that drops ::1's next slot before each open, and 3 comment lines change (check_caps header comment, 10c section line) | not-exercised | tests-diff.txt shows the changed lines; they await the r1 verifier's ruling (the coder may not rule). Reason: DECISIONS.md #140 entry |
