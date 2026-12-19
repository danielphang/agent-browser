# #313 report: date recipe without a text field before it, plus three readability nits

Final state at the gatekeeper: merged under the merge rule (`gates.txt`, `rebased-tests.txt`). Open nits and
the browser proof are deferred to #370 and #371.

## What changed

- `abx type` looks up a date or time field's first part inside the act, after the pacer's wait, and calls it `part`
  (`abx/abx/cli.py`, `cmd_type`). Before, the lookup ran before the wait, so a page that rebuilt the field's parts
  during the wait made `type` print `stale ref, run snapshot` while the agent's ref was still good (#283 review R3).
- `skills/browser/SKILL.md`, Date fields:
  - For a date covered by its own stretched calendar button, click the nearest text field (a `textbox` line) before
    it and press `Tab` until `snapshot --all` shows one of the date's parts `(focused)`. With no text field before
    it, press `Tab` the same way before any click on the page. The text says this route was tested only on a page
    just opened (#283 verifier RV1, r1 review R1).
  - "type every part in the order the field shows them" now ends with "then check the value with `snapshot --all`"
    (#283 review R2-1). Month and datetime-local fields stay with #311.
- Comments only, both in the tests commit `8f8d785d`: the `DOM.describeNode` allowlist entry names #283's use next to
  #9's (R2/V2), and the #283 block in `abx/tests/test_type.py` states the contract (R4).

The r1 verifier found two gaps in the r1 recipe text (V1, V2), and the rf1 fix wave closed both by deleting text.
"The nearest field before it that `click` does not refuse" became "the nearest text field": a click toggles a
checkbox or radio, may submit from a button, and opens a native menu on a select (V2). The route for a date with no
field before it was `Shift+Tab` from the field after it. That route ran in #283 and failed 3 of 3: its first press
reached no part, so a 02/16/2029 recipe set 2041-01-03 (`evidence/issues/283-date-field-type/rvf1-coder/recipe.txt`
line 830). A bare `Tab` right after `abx open` replaces it, as measured on `edge.html`, where the covered date is the
first field (`rvf1-coder/picker2.txt` lines 177-215). Raw excerpts: `rf1-coder/repro.txt`.

The r1 review found that the rf1 text, "press `Tab` the same way right after `abx open`", read as an order to open
the page, which the loop's rule 1 allows only for the start URL (R1). An agent that reached the page by a link, or
had clicked on it, had no route it was allowed to follow. The rvf1 fix wave states only the condition (no click on
the page yet) and says the route was tested only on a page just opened. Raw excerpts: this issue's
`rvf1-coder/r1-closure.txt`.

## Proof

- New test `test_date_field_rebuilt_while_the_act_waits_its_turn_is_still_pressed_in_its_first_part`: at the tests
  commit it fails with `stale ref, run snapshot` (`r1-coder/red.txt`, 1 failed, 770 passed); after the fix the full
  suite passes (`r1-coder/unit.txt`, `rf1-coder/unit.txt`, 771 passed). The r1 verifier ran the new test against
  main's code and got the same failure (`r1-verifier/main-vs-branch.txt`).
- Tests untouched since the tests commit (`rf1-coder/tests-untouched.txt`, `rvf1-coder/tests-untouched.txt`). The
  tests commit itself changes 3 comment lines (`r1-coder/tests-commit.txt`), which the r1 verifier ruled on in
  `DECISIONS.md`.
- Each keyboard route the recipe names ran in a browser in #283 (`rf1-coder/repro.txt`): a text field before the
  date, then `Tab` (`rvf1-verifier/recheck.txt` 6 of 6, `rvf1-coder/recipe.txt` 3 of 3), and a bare `Tab` after
  `abx open` on `edge.html` (`rvf1-coder/picker2.txt`, 1 run).
- After `git merge origin/main` (already up to date, base `e1c12349`) the full unit suite passes: 771 passed, exit 0
  (`rebased-tests.txt`). Every verdict's gate is in `gates.txt`: the last verifier (`rvf1-verifier`) and last
  reviewer (`r2-review`) both pass, with no blocking finding and no failed check.

## Unproven

- No new browser run in this issue. Lane B starts no Chrome. The routes the recipe names rest on #283's runs above.
- Inferred, not run: on `trip.html`, `Tab` from the text field before Depart reaches Return after Depart's parts. The
  `(focused)` check shows any stop on no part along the way.
- Not run: a bare `Tab` with no text field before the date on a page reached by a link, or after a click on the page
  (rvf1 verifier N1). #283's one run of that route opened `edge.html` with `abx open` first and clicked nothing.
- No integration run (lane B), so the focus checks are not exercised on this code. The `cli.py` change sends the same
  CDP methods and input events in the same order relative to each other (`r1-verifier/cdp-trace-diff.txt`); only the
  read-only part lookup moves after the pacer's wait. The diff does not touch launch or focus code.

## Deferred

- #370: the browser run of the covered-date recipe in a lane A or A2 throwaway Chrome (`trip.html` Return, after a
  refused `type`, after a click or a link). Covers the not-exercised RV1 proof and verifier nit N1.
- #371: test nits RR1 (a geometric clause in the `test_type.py` contract comment) and RR2 (the new test copies
  `run_type`'s setup). Both change test lines, so they need a verifier ruling there.
- Proposed follow-ups that named the `Shift+Tab` route or "any field `click` does not refuse" were not filed. The rf1
  fix wave removed both from the text.

## Decisions made without you

- Shipped the recipe on #283's browser runs, without the new run the issue suggests (`DECISIONS.md`, "#313: the
  covered-date recipe names only routes #283 ran in a browser").
- Appended the value check to the type-every-part sentence instead of narrowing it to date, time and week; #311 owns
  the narrowing.
- Merged with three nits and the browser proof deferred to #370 and #371 (`DECISIONS.md`, "#313: gatekeeper merges
  with three nits and the browser proof deferred").

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "issue's proof for RV1: the new SKILL.md recipe measured on edge.html (date first on the page) and trip.html (Return right after Depart) in a throwaway Chrome"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 771 passed after the fix | pass | `r1-coder/unit.txt` |
| main-vs-branch: the rebuilt-parts test fails at the tests commit 8f8d785d (main e1c12349 + tests) with `stale ref, run snapshot`, 1 failed / 770 passed; passes after the fix (unit.txt) | pass | `r1-coder/red.txt` |
| tests untouched since the tests commit (git diff 8f8d785d -- abx/tests stealth-check/t_abx.py is empty) | pass | `r1-coder/tests-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Lane B runs no integration test and starts no Chrome (kickoff). The cli.py change moves a read-only part lookup (DOM.describeNode, DOM.resolveNode, Runtime.callFunctionOn) from before the act into it; the input events and CDP methods are unchanged. |
| issue's proof for RV1: the new SKILL.md recipe measured on edge.html (date first on the page) and trip.html (Return right after Depart) in a throwaway Chrome | not-exercised | Lane B starts no Chrome. The text rests on 6/6 measured runs of click-the-field-before + Tab (evidence/issues/283-date-field-type/rvf1-verifier/recheck.txt, rvf1-coder/recipe-click.txt) and on `snapshot --all` marking the focused part `(focused)` (recheck.txt line 99); Shift+Tab from a field after the date is unmeasured. Recorded in DECISIONS.md. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "issue's proof for RV1: the new SKILL.md recipe measured on edge.html (date first on the page, Shift+Tab from the field after it) and trip.html (Return reached by Tab through Depart) in a throwaway Chrome", "R3 in a real Chrome: a page that rebuilds a date field's parts during the pacer's wait no longer gives `stale ref`"], "blocking": 0, "should_fix": 2, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch (cd abx && uv run pytest -q): 771 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| main-vs-branch: the new rebuilt-parts test against main's code fails with `stale ref, run snapshot` (1 failed, 37 passed in test_type.py + test_allowlist.py) and passes on the branch (38 passed); main's own full suite 770 passed vs branch 771; CDP calls and input events of `type` on a date and a time field identical main vs branch (260 lines each, diff empty) | pass | `r1-verifier/main-vs-branch.txt` |
| tests untouched since the tests commit 8f8d785d (diff empty); the tests commit's 3 changed lines are comments only (AST of main's top-level nodes unchanged in both files, 2 nodes added), ruled in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Kickoff: lane B, unit tests only; lane A owns the integration ports. The cli.py move sends the same CDP calls and input events (cdp-trace-diff.txt); only the read-only part lookup now runs after the pacer's wait, doc_of, ready_tab and Target.getTargets instead of before them. |
| issue's proof for RV1: the new SKILL.md recipe measured on edge.html (date first on the page, Shift+Tab from the field after it) and trip.html (Return reached by Tab through Depart) in a throwaway Chrome | not-exercised | Kickoff: unit tests only, no Chrome in this lane. The only measured runs (#283 rvf1-verifier/recheck.txt, 6 of 6) click a textbox directly before the date (recheck.py lines 32-35); see finding V1. |
| R3 in a real Chrome: a page that rebuilds a date field's parts during the pacer's wait no longer gives `stale ref` | not-exercised | Kickoff: no Chrome in this lane. Proven only against the fake CDP in the unit test (main-vs-branch.txt). |

Findings:
- **V1** (should-fix) Both paths RV1 exists for ship unmeasured. A date first on the page (edge.html) is reached by the new `Shift+Tab` from the field after it, and a date right after another covered date (trip.html Return) by `Tab` through the earlier date's parts and picker button; neither ran. The 6 of 6 runs the coder's DECISIONS entry and REPORT lean on all click a textbox directly before the date (recheck.py lines 32-35: From city -> Depart, Guest name -> Stretch date). If Shift+Tab lands somewhere the text does not predict (the picker button, the Year part), an agent following the skill sets the wrong part on exactly the pages this issue is about. — ../../283-date-field-type/rvf1-verifier/recheck.py lines 32-35; ../../283-date-field-type/r1-verifier/edge/www/edge.html line 12 (Stretch date is the first field); DECISIONS.md '#313: the covered-date recipe ships without a browser run' ('Shift+Tab from a field after the date is unmeasured')
- **V2** (should-fix) The recipe widens #283's measured 'click the text field before it' to any field. The nearest field can be a checkbox or radio (the click toggles it), a button (the click can submit), or a <select>, whose click on macOS opens a native menu that CDP keys cannot drive (cli.py cmd_select docstring), so the next Tab may not move focus as the recipe expects. An agent following the text changes page state it was not asked to change. — abx/abx/cli.py cmd_select docstring ('click the dropdown (focus; on macOS this opens its menu, which CDP keys can't drive)'); measured recipe used textboxes only: ../../283-date-field-type/rvf1-coder/recipe-click.txt ('click e2' = textbox "Guest name")

### rf1-coder — coder (fix wave 1 after the r1 verifier; folder rf1-coder) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave 1 after the r1 verifier; folder rf1-coder)", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "issue's proof for RV1: a new browser run of the recipe on edge.html and trip.html"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 771 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| tests untouched since the tests commit (git diff 8f8d785d -- abx/tests stealth-check/t_abx.py is empty); this wave changes only skills/browser/SKILL.md and DECISIONS.md | pass | `rf1-coder/tests-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Lane B runs no integration test and starts no Chrome (kickoff: unit tests only). This wave changes no code: SKILL.md and DECISIONS.md text only (skill-diff.txt). |
| issue's proof for RV1: a new browser run of the recipe on edge.html and trip.html | not-exercised | Lane B starts no Chrome. The text now names only routes #283 ran in a browser (repro.txt): a text field before the date, then Tab (recheck.txt 6/6, recipe.txt 3/3), and on edge.html a bare Tab right after open (picker2.txt lines 177-215, 1/1). The trip.html Return route (Tab through another covered date) is inferred, not run; proposed as a follow-up for lane A or A2. |

### r2-verifier — verifier (narrowed re-check after fix wave rf1) round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier (narrowed re-check after fix wave rf1)", "failed_checks": [], "not_exercised": ["issue's proof for RV1 in a browser: a new run of the shipped recipe on edge.html and trip.html (Return)", "integration run (stealth-check/t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch HEAD 40798545 (cd abx && uv run pytest -q): 771 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| main-vs-branch regression: origin/main e1c12349 (fetched this round, still the branch base) full suite 770 passed vs branch 771; the issue's R3 reproduction (branch test_type.py + test_allowlist.py on main's code) fails on main with `stale ref, run snapshot` (1 failed, 37 passed) and passes on the branch (38 passed). Main does no better than the branch anywhere in the suite. | pass | `r2-verifier/main-vs-branch.txt` |
| tests untouched since the tests commit 8f8d785d: no merge commits, git diff and first-parent log on abx/tests + stealth-check/t_abx.py both empty; the tests commit's 3 changed comment lines keep their r1 ruling in DECISIONS.md line 3114 (the fix wave's DECISIONS edit left it intact). The fix wave changed no test line, so nothing new to rule. | pass | `r2-verifier/tests-untouched.txt` |
| fix wave's own diff: docs and evidence only (no abx/, stealth-check/, TELLS.md or allowlist change); the branch's only code change vs main stays abx/abx/cli.py 2+/2-; no new CDP method, no new tell | pass | `r2-verifier/fix-wave-diff.txt` |
| issue's proof, unit-level parts (Done-when in INTENT.md): rebuilt-parts test red on main / green on branch, full suite green, tests untouched, SKILL.md carries RV1 (covered-date recipe with no text field before it) and R2-1 (`then check the value with snapshot --all`) | pass | `r2-verifier/main-vs-branch.txt` |
| issue's proof for RV1 in a browser: a new run of the shipped recipe on edge.html and trip.html (Return) | not-exercised | Kickoff: lane B, unit tests only, no Chrome. The two routes the text now names rest on #283 raw runs, re-read in v1-v2-recheck.txt: text field before the date then Tab (recheck.txt 6/6 SET-AS-WANTED, recipe.txt 3/3) and bare Tab after `abx open` on edge.html (picker2.txt lines 177-215, n=1, screen locked at the time; a keyboard value check, not a focus check). trip.html Return was never a run target (the only `"Return"` hit is snapshot text in recheck.txt). Proposed as follow-up in new_issues. |
| integration run (stealth-check/t_abx.py) | not-exercised | Kickoff: lane A owns its ports; unit tests only. The fix wave changed no code (fix-wave-diff.txt); the r1 verifier's CDP trace showed type's calls and input events identical main vs branch (r1-verifier/cdp-trace-diff.txt). |

### r1-review — code reviewer (correctness, readability, docs; lenses: minimize reader load, test behavior not implementation) round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code reviewer (correctness, readability, docs; lenses: minimize reader load, test behavior not implementation)", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "issue's proof for RV1 in a browser: the shipped recipe run on edge.html and trip.html"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch HEAD 23231f7c (cd abx && uv run pytest -q): 771 passed, exit 0 | pass | `r1-review/unit.txt` |
| main-vs-branch: the new rebuilt-parts test on main's cli.py (origin/main e1c12349, scratch copy) fails with `stale ref, run snapshot`; on the branch it passes | pass | `r1-review/main-vs-branch.txt` |
| tests untouched since the tests commit 8f8d785d (diff empty, no merge commits); the tests commit's 3 removed lines vs main are comments, ruled in DECISIONS.md; branch code change is abx/abx/cli.py 2+/2- only | pass | `r1-review/tests-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Kickoff: lane B, unit tests only; lane A owns the integration ports. |
| issue's proof for RV1 in a browser: the shipped recipe run on edge.html and trip.html | not-exercised | Kickoff: no Chrome in this lane. The routes rest on #283 runs (picker2.txt lines 177-215, recheck.txt), which the r2 verifier re-read; trip.html Return was never run. |

Findings:
- **R1** (should-fix) The route for a covered date with no text field before it says to press Tab 'right after `abx open`, before you click anything'. Loop rule 1 (SKILL.md:36-37) allows `abx open` only for the start URL. An agent that reached the date's page by a click, or already clicked on it (filled a field after the date), has no sanctioned way to get back to that state: it either re-opens a URL the skill tells it not to open (and loses what it entered) or has no route. The only measured run opened the page with `abx open` as its first step (picker2.py line 22), so the text covers just the start-URL case while reading as an instruction to open. — findings.txt (SKILL.md lines 36-37 and 61-66; #283 rvf1-coder/picker2.txt lines 177-181, picker2.py line 22)

### rvf1-coder — coder (fix wave 1 after the r1 review; folder rvf1-coder) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave 1 after the r1 review; folder rvf1-coder)", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "issue's proof for RV1: a new browser run of the recipe on edge.html and trip.html"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 771 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests untouched since the tests commit (git diff 8f8d785d -- abx/tests stealth-check/t_abx.py is empty, no merge commits); this wave changes only skills/browser/SKILL.md and DECISIONS.md | pass | `rvf1-coder/tests-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Kickoff: unit tests only; lane A owns the integration ports. This wave changes no code: SKILL.md and DECISIONS.md text only (skill-diff.txt). |
| issue's proof for RV1: a new browser run of the recipe on edge.html and trip.html | not-exercised | Kickoff: no Chrome in this lane. The no-text-field route now states its condition (no click on the page yet) and its tested scope (a page just opened), which is the one #283 run (283-date-field-type/rvf1-coder/picker2.txt lines 177-215, opened with abx open). A bare Tab on a page reached by a link stays unrun. |

### rvf1-verifier — verifier (narrowed re-check after review fix wave 1; folder rvf1-verifier) round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier (narrowed re-check after review fix wave 1; folder rvf1-verifier)", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "integration run (stealth-check/t_abx.py)", "issue's proof for RV1 in a browser: a new run of the shipped recipe on edge.html and trip.html"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 4ecef701 (cd abx && uv run pytest -q): 771 passed, exit 0; origin/main e1c12349 fetched this round is still the branch base | pass | `rvf1-verifier/unit.txt` |
| tests untouched since tests commit 8f8d785d: no merge commits, git diff and first-parent no-merges log on abx/tests + stealth-check/t_abx.py both empty; the tests commit's 3 changed comment lines keep their r1 verifier ruling (DECISIONS.md line 3118). The fix wave changed no test line, so nothing new to rule. | pass | `rvf1-verifier/tests-untouched.txt` |
| fix wave's own diff (4a1c4d65..4ecef701): SKILL.md 2 lines, DECISIONS.md and evidence only; no abx/, stealth-check/, TELLS.md or allowlist change, so no new CDP method or tell; the branch's only code change vs main stays abx/abx/cli.py 2+/2- | pass | `rvf1-verifier/fix-wave-diff.txt` |
| main-vs-branch regression run | not-exercised | Not re-run: no abx/ file changed since 4a1c4d65 (fix-wave-diff.txt) and origin/main is still e1c12349, the base r2-verifier/main-vs-branch.txt and the r1 review compared against. The fix wave is SKILL.md/DECISIONS.md text. |
| integration run (stealth-check/t_abx.py) | not-exercised | Kickoff: unit tests only, lane A owns the integration ports. The fix wave changes no code. |
| issue's proof for RV1 in a browser: a new run of the shipped recipe on edge.html and trip.html | not-exercised | Kickoff: no Chrome in this lane. The text now names only the scope #283 ran (picker2.txt lines 177-197: abx open, snapshot, Tab, no click), checked in r1-check.txt section 2. |

### r2-review — code reviewer (correctness, readability, docs; lenses: minimize reader load, test behavior not implementation) round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code reviewer (correctness, readability, docs; lenses: minimize reader load, test behavior not implementation)", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "issue's proof for RV1 in a browser: the shipped recipe run on edge.html and trip.html"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 1d9db76d (cd abx && uv run pytest -q): 771 passed, exit 0 | pass | `r2-review/unit.txt` |
| main-vs-branch: branch test_type.py + test_allowlist.py on origin/main e1c12349's code (git archive scratch copy) fail 1 (the rebuilt-parts test, `stale ref, run snapshot`), 37 passed; on the branch 38 passed. origin/main is still the merge base. | pass | `r2-review/main-vs-branch.txt` |
| tests untouched since tests commit 8f8d785d: no merge commits, first-parent no-merges log on abx/tests + stealth-check/t_abx.py empty; the tests commit's 3 removed lines vs main are comments (the describeNode ALLOW line keeps its entry, loses only its trailing comment), ruled in DECISIONS.md line 3118 | pass | `r2-review/tests-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | Kickoff: lane B, unit tests only; lane A owns the integration ports. |
| issue's proof for RV1 in a browser: the shipped recipe run on edge.html and trip.html | not-exercised | Kickoff: no Chrome and no real or local browser run in this lane. The recipe names only routes #283 ran; spot-checked recheck.txt 95-101 ((focused) on a part in snapshot --all) and recipe.txt 830 (Shift+Tab 3 of 3 wrong, so dropping it was right), quoted in findings.txt. |
