# #186 Docs match the code: README, DESIGN-abx.md, TELLS.md, tests/CONTRACT.md

**What changed (docs only).** Every line #186 cites now says what its cited code does; `r1-coder/bullets.md` maps
each bullet to the code line it was checked against.

- README: no line count or CDP method count ("a short CDP allowlist, enforced by a unit test"); "These scripts"; CI
  runs on Ubuntu, skips Markdown/`evidence/`-only changes and skips the one test that needs a Mac's Chrome data dir.
- DESIGN-abx.md: `upload` and per-window caps leave the non-goals; launch restore as built (pid + bundle, 2 s of
  `restore_front`, `open -b` or JXA by pid, TESTED #4); cdp.py's event handlers and `event()`; the hit test is
  `DOM.getNodeForLocation`; non-ASCII text is typed, only non-printables are a usage error.
- TELLS.md: A1 (abx launches Chrome), A7 (no "non-default port"; the default is 9222), B6 and D4 (pacing staggers act
  starts, it does not keep one act in flight), C7 (uniform wheel steps, no easing), D9 (`DOM.getNodeForLocation`).
- abx/tests/CONTRACT.md: `Pacer.response` takes `landed_domain`; `format_snapshot` lists `find`/`on_screen`/`frames`;
  `pick_new_tab` never adopts an orphan.

**Proof it works.** The issue's Done-when grep is empty on the branch and prints 8 lines on main
(`r1-verifier/done-when-grep.txt`). Two independent checkers compare every CONTRACT.md row with `inspect.signature`:
the coder's (`r1-coder/check_contract.py`, main fails 3 rows, branch 0) and the verifier's (`r1-verifier/contract_vs_code.py`,
32 rows with defaults and kinds plus the changed rows' behaviour, main fails 4, branch 0). Each of the 17 bullets plus
TELLS D4 was audited against the code, with the runtime claims run on the real functions and the real `abx` CLI
(`r1-verifier/bullets-audit.txt`). Unit suite 500 passed at every round and after merging `origin/main`
(`rebased-tests.txt`). No shipped code, skill or test `.py` changed.

**Test-change ruling.** The three changed CONTRACT.md rows under `abx/tests/` were ruled **accepted** by the r1
verifier (DECISIONS.md, "Test-change ruling: abx/tests/CONTRACT.md rows in #186"). No test line is unruled.

**Gatekeeper.** `gates.txt`: coder, verifier and reviewer gates all pass (0 blocking, 0 should-fix; nits only).
Spot-checked `r1-verifier/done-when-grep.txt`, `r1-verifier/contract-main-vs-branch.txt`, `r1-review/unit.txt` and
`r1-review/tests-diff.txt`; each says what its verdict claims. `git merge origin/main` was a no-op (main still 14bb58a).

**Unproven / not-exercised.** `stealth-check/t_abx.py` was not run: the change is docs only (no browser behaviour can
differ from main), and lane A owns its ports. Focus checks are therefore not exercised, but the diff touches no launch
or focus code.

**Deferred (nits, filed as their own issues, not blocking).**
- r1 verifier V1: no unit test pins that `pick_new_tab` refuses a lone orphan → #201.
- r1 coder C3: nothing checks CONTRACT.md signatures against the code → #202.
- r1 coder C4: DESIGN-abx.md "~100-line client" and its Layout block missing `t_upload.py` → #203.
- r1 review R1 (this report and the PR body said the ruling was pending) is fixed in this report and the PR body.
- C1 (ruling needed) and C2 (D4 fixed with B6) are closed: the ruling exists, D4 is recorded in DECISIONS.md.

**Decisions made without you** (DECISIONS.md, #186 entry). A7 drops the false mitigation instead of moving the default
port off 9222 (moving it is a behaviour change). D4 is fixed with B6 although the issue's list skips it, because its
Done-when grep matches it. B6/D4 now say a slow act can overlap the next one, measured in `r1-coder/pacing-overlap.txt`;
making acts one-at-a-time per domain would be code, not docs.

## Evidence

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-186-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 14bb58a + docs diff: 500 passed | pass | `r1-coder/unit.txt` |
| tests diff vs origin/main (docs-only, no tests commit): no test code line changed (abx/tests/*.py, stealth-check/t_abx.py); abx/tests/CONTRACT.md has 3 changed doc rows, ruled by the r1 verifier (finding C1) | pass | `r1-coder/tests-diff.txt` |
| issue proof 1: the issue's grep over README.md DESIGN-abx.md TELLS.md prints nothing (exit 1); main prints 8 lines | pass | `r1-coder/branch-grep.txt` |
| issue proof 2: every CONTRACT.md row's parameter list equals inspect.signature of the code, and neither the pick_new_tab row nor the code adopts a lone orphan (check_contract.py exit 0; main exit 1 on Pacer.response, format_snapshot, pick_new_tab) | pass | `r1-coder/branch-contract.txt` |
| issue proof 3: each bullet checked line by line against the cited code (table in bullets.md); runtime facts: line count, allowlist size, key_for_char on non-ASCII and non-printables, abx type usage error exit 2, scroll_steps, default port, CI runner, skipif, ABX_IT_BASE, hit test | pass | `r1-coder/code-facts.txt` |
| B6/D4 rewrite: two agents on one domain, B's act starts at 3.2 s during A's 10 s act (pacing does not keep one act in flight) | pass | `r1-coder/pacing-overlap.txt` |
| wider grep for cited phrases the issue's grep misses (D9 elementFromPoint, 'Characters outside the table', 'Both scripts', upload and caps non-goals, UNTESTED flicker): 7 lines on main, none on the branch | pass | `r1-coder/wider-grep.txt` |
| main vs branch, same grep and CONTRACT check: main 8 hits and 3 failures, branch 0 and 0; no check passes on main and fails on the branch | pass | `r1-coder/main-vs-branch.txt` |
| integration t_abx.py | not-exercised | docs-only change (README, DESIGN-abx.md, TELLS.md, DECISIONS.md, abx/tests/CONTRACT.md); no browser behaviour changed, and this lane may not run t_abx.py (lane A owns its ports) |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-186-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 53e09ad: 500 passed, exit 0 (re-run by the verifier) | pass | `r1-verifier/unit.txt` |
| tests-untouched diff vs origin/main (docs-only, no tests commit): no test .py or stealth-check line changed; abx/tests/CONTRACT.md has 3 changed doc rows, ruled accepted by this verifier in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof 1: the issue's exact Done-when grep over README.md DESIGN-abx.md TELLS.md prints nothing on the branch (exit 1); 8 lines on origin/main | pass | `r1-verifier/done-when-grep.txt` |
| issue proof 2: every CONTRACT.md signature row (32) equals inspect.signature in names, kinds and defaults, and the 3 changed rows' behaviour reproduces (lone orphan -> None; response holds both domains, persists streaks, resets both, records nothing when both skipped); independent checker, origin/main fails 4 | pass | `r1-verifier/contract-main-vs-branch.txt` |
| issue proof 3: each of the 17 bullets plus TELLS D4 checked line by line against code; runtime facts exercised on the real functions and the real abx CLI (key_for_char on 13 chars, abx type tab -> exit 2, scroll_steps, default port, CI runner, the one skipif, ABX_IT_BASE, hit test); pacing overlap reproduced over 5 seeds | pass | `r1-verifier/bullets-audit.txt` |
| main-vs-branch, same reproductions: unit suite 500 passed on both (code identical); grep 8 vs 0; CONTRACT check 4 vs 0 failures; main better on none | pass | `r1-verifier/main-vs-branch.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run by instruction: lane A owns its ports, and this lane runs unit tests only. The PR changes no shipped code (tests-diff.txt: abx/abx, skills/ untouched), so no browser behaviour can differ from main. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-186-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head 13c2341: 500 passed, exit 0 (re-run by the reviewer) | pass | `r1-review/unit.txt` |
| tests-untouched diff vs origin/main 14bb58a (merge base): no abx/tests/*.py, stealth-check, abx/abx or skills/ line changed; only abx/tests/CONTRACT.md's 3 doc rows, ruled accepted by the r1 verifier at DECISIONS.md:1293 | pass | `r1-review/tests-diff.txt` |
| issue proof: the issue's Done-when grep over README.md DESIGN-abx.md TELLS.md at 13c2341 prints nothing (exit 1); every CONTRACT row the PR changed matches inspect.signature, and a lone orphan returns None | pass | `r1-review/done-when-grep.txt` |
| doc claims the PR adds, exercised on the real functions: accented letters on the base key (shift for capitals), CJK/euro/NBSP/emoji/combining mark code "" keyCode 0, tab/newline/ZWSP/soft hyphen rejected; uniform 80-120 px / 30-90 ms wheel steps; default port 9222; the three changed CONTRACT signatures (the first default-port call in the file raised on the reviewer's wrong argument order, not on abx; the re-run at the end is the result) | pass | `r1-review/code-facts.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run by instruction (lane A owns its ports; unit tests only). The PR changes no shipped code or skill (tests-diff.txt), so no browser behaviour can differ from main. |
