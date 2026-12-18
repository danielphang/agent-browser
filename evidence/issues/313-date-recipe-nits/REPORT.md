# #313 report: date recipe without a text field before it, plus three readability nits

Status after the r1 coder. The verifier, reviewer and gatekeeper rounds add their sections below.

## What changed

- `abx type` looks up a date or time field's first part inside the act, after the pacer's wait, and calls it `part`
  (`abx/abx/cli.py`, `cmd_type`). Before, the lookup ran before the wait, so a page that rebuilt the field's parts
  during the wait made `type` print `stale ref, run snapshot` while the agent's ref was still good (#283 review R3).
- `skills/browser/SKILL.md`, Date fields:
  - For a date covered by its own stretched calendar button, start from the nearest field before it that `click`
    does not refuse and press `Tab` until `snapshot --all` shows one of the date's parts `(focused)`. With no such
    field before it, start from the nearest one after it and press `Shift+Tab` (#283 verifier RV1).
  - "type every part in the order the field shows them" now ends with "then check the value with `snapshot --all`"
    (#283 review R2-1). Month and datetime-local fields stay with #311.
- Comments only, both in the tests commit `8f8d785d`: the `DOM.describeNode` allowlist entry names #283's use next to
  #9's (R2/V2), and the #283 block in `abx/tests/test_type.py` states the contract (R4).

## Proof

- New test `test_date_field_rebuilt_while_the_act_waits_its_turn_is_still_pressed_in_its_first_part`: at the tests
  commit it fails with `stale ref, run snapshot` (`r1-coder/red.txt`, 1 failed, 770 passed); after the fix the full
  suite passes (`r1-coder/unit.txt`, 771 passed).
- Tests untouched since the tests commit (`r1-coder/tests-untouched.txt`). The tests commit itself changes 3 comment
  lines (`r1-coder/tests-commit.txt`); the r1 verifier rules on them in `DECISIONS.md`.

## Unproven

- The new SKILL.md recipe was not run in a browser. The issue asks for a run on `edge.html` and `trip.html`; lane B
  starts no Chrome. The click-the-field-before-then-`Tab` part rests on 6 of 6 measured runs from #283
  (`evidence/issues/283-date-field-type/rvf1-verifier/recheck.txt`). `Shift+Tab` from a field after the date is
  unmeasured. `DECISIONS.md` records the decision.
- No integration run (lane B). The `cli.py` change sends the same CDP methods and input events in the same order
  relative to each other; only the read-only part lookup moves after the pacer's wait.

## Decisions made without you

- Shipped the RV1 recipe without the browser measurement the issue suggests, as above (`DECISIONS.md`, "#313: the
  covered-date recipe ships without a browser run").
- Appended the value check to the type-every-part sentence instead of narrowing it to date, time and week; #311 owns
  the narrowing.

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
