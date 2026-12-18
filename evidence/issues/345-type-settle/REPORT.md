# #345 `type --settle`: the next snapshot shows the suggestions

## What changed

`abx type <ref> "<text>" --settle` waits for the page to settle after the last key, as `press` does
(`settle(nav_s=1.5)`). A `snapshot` taken at once then lists what the page shows a moment after typing, such as the
suggestions an autocomplete box lists after a debounce and a fetch. Plain `type` returns at its last key, as on main.
The code change is four lines in `abx/abx/cli.py`: the flag and the settle under it. `SKILL.md`, `README.md` and
`DESIGN-abx.md` name the flag, and `DECISIONS.md` records why it is a flag.

## Why a flag

The issue set the rule: settle by default, unless the settle adds more than 1 s to the median `type` on its fixture.
It adds about 1.5 s, so the settle went behind `--settle`. The fixture is `stealth-check/www/typesettle.html`: a
combobox that lists three suggestions 900 ms after the last key, and a plain field with no listener. Each run is 10
`type`s per field with main's abx and 10 with the branch's, on one throwaway Chrome (`r1-coder/measure/measure.py`).

| run | combobox, median `type` | plain field, median `type` | last key to end (combobox / plain) |
|---|---|---|---|
| prototype that always settled (`r1-coder/measure/prototype-default.txt`) | +1.72 s | +1.65 s | +1.57 s / +1.55 s |
| shipped `type --settle` (`r1-coder/measure/settle-flag.txt`) | +1.31 s | +1.32 s | +1.52 s / +1.52 s |

A whole `type` also holds the pointer's path and the human key timing, both random, so main's own median `type` on
the combobox moved from 2.09 s to 2.43 s between the two runs. The time from the last key the page logged to the end
of the command leaves both out (`tails.txt` in each run folder). The floor is in settle: with `nav_s=1.5` it returns
no sooner than 1.5 s while the URL stays the same.

In both runs main's `snapshot` right after `type` listed none of the three suggestions (0 of 10). The branch's
listed all three (10 of 10). Every run on both sides logged the keydowns of `San F` and one mousedown, so the settle
sends no input.

## Integration

Four `t_abx.py` runs, lane A, screen locked (`r1-coder/flakes.txt`). Checks 217 and 218 passed in all four, 12 of 12
fresh loads. Repeat 1 passed every gating check (217 PASS, exit 0). Runs 1, 3 and 4 each failed one other check, each
a tracked flake that also fails on main: check 113 (0 of 3 repeats failed) and check 114 in #209, check 63 in #149.
Their key window or popup timing caused them. Plain `type`, `click` and `wait` run the same code as main.

## Not proven or not exercised

- Focus checks and the #233 prerender check: not exercised, because the screen was locked in every run. The diff
  touches no launch, focus or prerender code.
- Real sites: none used. The fixture models one debounce-and-fetch box that lists its suggestions 900 ms after
  the last key.
- A slower list is missed. Settle returns once the page has stayed the same for two polls and 1.5 s have passed, so a
  list that first shows more than 1.5 s after the settle starts is not in the page when `type --settle` returns
  (`r1-coder/slow-list.txt`, `Tab.settle` on a fake clock). `press` has the same limit. SKILL.md tells the agent to
  snapshot again a moment later.

## Deferred

Nothing deferred. Three nits are in `r1-coder/verdict.json`: the tracked flakes, Comment Sicko done by hand,
and the slow-list limit above.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 39bb134d on main's abx code (41c5f953): the --settle test fails because main has no way to settle after typing (`unrecognized arguments: --settle`, exit 2); the no-flag test passes, as on main; 770 others pass | pass | `r1-coder/red.txt` |
| full unit suite at 42908faf: 771 passed | pass | `r1-coder/unit.txt` |
| issue proof, unit: with a fake Chrome on a fake clock, `type e7 "San F" --settle` reads the page only after its last key event and returns only after the page shows its suggestions; without --settle nothing reaches Chrome after the last key. Mutations: no settle (fails), settle giving up at 0.6 s (fails), settle without the flag (the no-flag test fails, with 16 older tests whose fakes do not answer the poll) | pass | `r1-coder/mutation.txt` |
| issue proof, integration: checks 217 and 218, `abx type <ref> "San F" --settle` then `abx snapshot` at once lists the three options, and the page saw one mousedown and the keydowns of `San F`: 3 of 3 fresh loads in each of 4 runs (12 of 12) | pass | `r1-coder/flakes.txt` |
| issue proof, measured: 10 runs per field, main `type` vs branch `type --settle`: median whole `type` +1.31 s (combobox) and +1.32 s (plain); last key to end +1.52 s and +1.52 s; the always-settle prototype gave +1.72/+1.65 s and +1.57/+1.55 s. Over 1 s, so the flag form ships | pass | `r1-coder/measure/settle-flag.txt` |
| issue proof, no input during the settle: the probe on typesettle.html logged the keydowns `San F`, five trusted input events and one mousedown per load, no hidden or unfocused input, no programmatic focus; probe-wide checks A1, B1, C1, B2, B5, C7/C11, C2, C10, A4, A11, B3 pass in run 1 | pass | `r1-coder/settle-probe.txt` |
| issue proof, docs: SKILL.md's `type` entry and a new suggestion-box pattern say `--settle` waits for the page to settle, and that a list slower than about 1.5 s can still be missing; README and DESIGN-abx.md name the flag; DECISIONS.md records the measurement and the outcome | pass | `r1-coder/code-and-docs-diff.txt` |
| main-vs-branch regression run (measure/settle-flag): main and branch both exit 0 in 20 of 20 `type`s, keydowns `San F` and one press in every run; main's snapshot right after `type` lists 0 of 10 suggestions, the branch's after `type --settle` 10 of 10; main does better on nothing | pass | `r1-coder/measure/settle-flag.txt` |
| integration t_abx.py, lane A, screen locked, repeat 1 at 42908faf: 217 PASS, 0 FAIL, 6 not exercised, exit 0 | pass | `r1-coder/integration-2.txt` |
| integration flakes: runs 1, 3 and 4 each failed one check outside this diff: 113 (0 of 3 repeats fail; #209), 63 (#149), 114 (#209). Each is a tracked flake that also fails on main | pass | `r1-coder/flakes.txt` |
| tests-untouched: `git diff 39bb134d -- abx/tests stealth-check/t_abx.py` is empty; the tests commit removes 0 lines; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| allowlist: no CDP method added (settle's reads use the allowlisted Runtime.evaluate and Page.createIsolatedWorld); test_allowlist.py passes in the full suite | pass | `r1-coder/code-and-docs-diff.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) and the #233 prerender check | not-exercised | screen locked: screen-state.txt and screen-state-2/3/4.txt show com.apple.loginwindow; integration*.txt list 6 NOT-EXERCISED. The diff touches no launch, focus or prerender code |
