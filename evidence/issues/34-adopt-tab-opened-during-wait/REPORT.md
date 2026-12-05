# #34 — a tab the page opens during a non-act command is adopted by the next command

## What changed

`Run.close()` (abx/abx/cli.py) used to write `state["seen"]` from a fresh `Target.getTargets` at command end, so a tab
the page opened *during* `wait --text`, `snapshot`, `text` or `screenshot` was recorded as already known and the next
command's late-tab check skipped it. Now `attach()` remembers the page targets open at command start (`self.known`)
and `close()` saves those plus the current tab as `seen`. A tab opened during any command therefore still looks new
to the next command, whose `attach()` adopts it under the unchanged `openerId` rule (orphans and other agents' tabs
are never adopted). Net effect in cli.py: +7/-5 lines, one CDP call removed from `close()`, no CDP method added
(allowlist test green). Docs: skills/browser/SKILL.md, DESIGN-abx.md, DECISIONS.md. Tests: abx/tests/test_tabs.py
(fake CDP) and a gating `t_abx.py` check on the new local page stealth-check/www/waitpopup.html.

## Proof

- Red on main's code, green on the branch: unit (`r1-coder/red.txt` → `r1-coder/unit.txt`) and integration
  (`r1-coder/integration-red.txt`: only the #34 check fails → `r1-coder/integration.txt`, 65 PASS / 0 FAIL).
- Verifier re-ran integration on the final code with the screen unlocked: 65 PASS / 0 FAIL, including the #34 check
  (`wait` prints no `new tab:`, the next `snapshot` prints `new tab: http://127.0.0.1:8771/waitpopup.html?popup=1`) and
  the gating focus checks (launch restore, no focus steal during commands, restore after new-tab click)
  (`r1-verifier/integration.txt`, `r1-verifier/screen-state.txt`).
- Main-vs-branch on the verifier's own harness: main never adopts (`r1-verifier/repro-main.txt` S1/S2), the branch
  adopts on the next command, also after a timed-out wait (`r1-verifier/repro-branch.txt` S1/S2); orphan tabs and
  another agent's window are not adopted on either (S4/S5).
- Gatekeeper spot checks: opened `r1-verifier/repro-branch.txt` (S1 `wait` no `new tab:`, next snapshot `new tab: …?popup=1`;
  S2 same after exit 1), `r1-verifier/repro-main.txt` (RESULT line: all adoption flags false on main),
  `r1-verifier/integration.txt` (line 55 #34 PASS; line 68/71 focus PASS; SUMMARY 65 PASS 0 FAIL),
  `r1-review/unit.txt` (248 passed) and `r1-verifier/tests-diff.txt`. All match the verdicts. Gates: `gates.txt`
  (coder, verifier, reviewer all `pass`). Rebased unit run: `rebased-tests.txt`.

## Test changes

No test line changed after the tests commit 7149758 (empty diff). The tests commit itself changed one existing
`t_abx.py` line (the gating "no focus steal" list excludes the #34 check's `wait` command, measured as INFO instead);
ruled and accepted by the r1 verifier in DECISIONS.md (#34), with main-side evidence that the page, not abx, brings
Chrome forward there.

## Unproven / not-exercised

- Two popups during one wait: Chrome blocked the second, so multi-popup adoption was not exercised (verifier summary).
- Reviewer did not run integration itself (role reads the diff; coder and verifier both ran it on this code).
- Chrome coming to the front during a `wait` because of the page's own late popup is unchanged and tracked in #32.

## Deferred

- #130 — `wait --text` does not see text in a tab the page opens during the wait (coder C2).
- #131 — adopted popup windows: later `abx open` loads inside the popup window, A4 outer == inner (verifier V2).
- #132 — Follow-up to #34: nits R1 (DECISIONS wording), R2 (test_tabs parametrize), R3/V1 (SKILL.md wrap), C1.

## Decisions made without you

- Fix in `close()` (covers every command, deletes a CDP call) rather than a new-tab check inside `cmd_wait`
  (DECISIONS.md #34).
- The #34 check's `wait` command is excluded from the gating focus-steal check and measured as INFO (DECISIONS.md #34,
  ruled by the verifier).
- Merged after one round with only nits open; nits and the two out-of-scope findings filed as #130–#132
  (DECISIONS.md #34, gatekeeper line).

Closes #34

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-34-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red unit run on the tests commit (main's code): 3 parametrized test_tabs cases fail (next command stays on opener 'A' instead of 'B'); 1 passes | pass | `r1-coder/red.txt` |
| red integration on the tests commit 7149758 (main's code): only the #34 check fails (wait printed no new tab, next snapshot stays on waitpopup.html); 64 PASS | pass | `r1-coder/integration-red.txt` |
| unit suite green on the branch (248 passed) | pass | `r1-coder/unit.txt` |
| integration t_abx.py on the branch: 65 PASS, 0 FAIL, exit 0, incl. the #34 check and the focus checks (screen unlocked) | pass | `r1-coder/integration.txt` |
| tests untouched since the tests commit (git diff 7149758 -- abx/tests stealth-check/t_abx.py is empty) | pass | `r1-coder/tests-diff.txt` |
| issue proof: a tab the local page opens during `abx wait --text` is not adopted by that wait and is adopted by the next command ('new tab: http://127.0.0.1:8771/waitpopup.html?popup=1') | pass | `r1-coder/integration.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-34-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch ff956dc, re-run by the verifier: 248 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on the branch, re-run by the verifier with the screen unlocked (screen-state.txt: claudefordesktop frontmost): 65 PASS, 0 FAIL, exit 0, incl. the #34 check and the gating focus checks | pass | `r1-verifier/integration.txt` |
| tests untouched since the tests commit 7149758 (empty diff); the one changed main line (the focus-steal exclusion) is ruled in DECISIONS.md by this verifier | pass | `r1-verifier/tests-diff.txt` |
| issue proof, verifier's own harness on local pages: S1 `wait --text` prints no `new tab:`, the next `snapshot` prints `new tab: …/waitpopup.html?popup=1` and drives it, the command after prints no second `new tab:`; S2 also when the wait times out (exit 1) | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch regression run of the same script (main a29aa5b): main fails S1/S2 (no adoption, bug reproduced); negative cases identical on both: S4 orphan tab (no openerId) and S5 another agent's window opened during wait are never adopted; focus during wait identical (Chrome activates for the page's popup on both) | pass | `r1-verifier/repro-main.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-34-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run by the reviewer"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch 3b05a69, re-run by the reviewer: 248 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched since tests commit 7149758 (empty diff); the one changed main line is ruled in DECISIONS.md (#34, r1 verifier) | pass | `r1-review/tests-diff.txt` |
| issue proof read from raw files: t_abx.py #34 check PASS (wait prints no `new tab:`, next snapshot prints `new tab: .../waitpopup.html?popup=1`), 65 PASS 0 FAIL, screen unlocked; verifier's main-vs-branch run: main never adopts (repro-main.txt S1/S2), branch adopts (repro-branch.txt:22,53), orphan/other-agent tabs not adopted on either | pass | `r1-review/../r1-coder/integration.txt` |
| integration run by the reviewer | not-exercised | Reviewer role reads the diff; coder and verifier each ran t_abx.py on this code (r1-coder/integration.txt, r1-verifier/integration.txt), only one lane may run it |
