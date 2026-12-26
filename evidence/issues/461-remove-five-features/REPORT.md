# Remove forward, tabs, wait --url, wait --ref --value and the sorted mark (#461)

## What changed

abx loses five features that loop 5 added and no agent has used on a real site. The fix commit (e45bd795) sits on
the tests commit (ddbb02dc).

- `abx forward`, `abx tabs`, `abx wait --url` and `abx wait --ref … --value` are argparse usage errors (exit 2).
  `cmd_forward`, `cmd_tabs`, `has_value` and the url and value branches of `cmd_wait` go, with the `wait` parameter
  of `Tab.location` that only the url branch passed. `cmd_back` keeps the history read after the pacing wait,
  through `previous_entry`.
- `snapshot` no longer prints `sorted <value>` on a sorted column or row header: `HEADERS`, `SORTS`, `Tab.sorts`
  and the `sort` carry in `format_snapshot` go. The grid row range keeps `HOLDER_JS`, `_holder` and `_attrs`.
- `skills/browser/SKILL.md` drops the text for all five (8581 to 8216 words). The `--help` lines, the README rows,
  the `DESIGN-abx.md` entries and the `aria-sort` clause of TELLS B13 go too. `abx/tests/CONTRACT.md` had no entry
  for any of them. `DECISIONS.md` records the removal with the issue's reason.
- Tests and integration checks of removed behaviour go, and checks of kept behaviour stay, rewritten. The table
  below lists each one.
- The pages only removed checks loaded go (`hist-a.html` to `hist-c.html`, `tabs2.html`, `tabs3.html`), with the
  link on `tabs.html` that started the tab chain and the Sort by price link on `spinner.html`. `table.html?form=` now makes its Season
  scoring table set `aria-rowcount`, for the rewritten form check.

## Proof

### Each removed command or option is a usage error

On the branch, before any run starts (`r1-coder/usage.txt`):

```
$ abx forward
abx: error: argument command: invalid choice: 'forward' (choose from snapshot, text, screenshot, open, click, hover, drag, type, select, press, scroll, upload, back, wait)
exit=2
$ abx wait --url sort=price
abx wait: error: one of the arguments --text --gone --state is required
exit=2
$ abx wait --text x --url sort=price
abx: error: unrecognized arguments: --url sort=price
exit=2
$ abx wait --ref e12 --state enabled --value SFO
abx: error: unrecognized arguments: --value SFO
exit=2
```

`abx tabs` gives the same `invalid choice` line, and `abx wait --ref e12 --value SFO` the same `one of the arguments`
line. The unit test `test_removed_commands.py` asserts all six; on main's code it fails all six
(`r1-coder/red.txt`: `6 failed, 1222 passed`). A search of `abx/abx/` for the removed handlers, names and options
finds nothing; on main the same search finds 37 lines (`r1-coder/no-handler-grep.txt`).

### Kept behaviour, main against the branch

`r1-coder/regress.py` ran the same 45 commands on main's pages with main's abx (8cd9cdc3), then with the branch's,
each on a fresh throwaway Chrome (CDP 9340, web 8790). `r1-coder/compare.py` compared them command by command
(`r1-coder/regression-compare.txt`):

```
SUMMARY: 45 commands; removed 4, same 37, sorted-mark 3, usage-text 1; branch slower than main by at most 2.74 s on one command
```

The 37 identical commands include `back` in the tab's history, `back` out of a tab a link opened (`closed tab:
http://127.0.0.1:8790/tabsdetail.html?id=1`, then `url=http://127.0.0.1:8790/tabsjourney.html title=Hotel results`),
`wait --text`, `wait --gone`, `wait --ref --state` and their timeouts, and the sortable table's open, clicks and
`text`. The three `sorted-mark` rows are the table snapshots:

```
main:   - button "Points" (focused, sorted ascending) [e164]
branch: - button "Points" (focused) [e164]
```

The four `removed` rows are `forward`, `tabs`, `wait --url` and `wait --ref --value`: exit 0 on main, exit 2 on the
branch. The `usage-text` row is `wait --ref` with no `--state`: exit 2 in both, and the branch's message no longer
lists `--url` and `--value`. The 2.74 s is `wait --gone` on spinner.html, whose overlay lasts a random 3 to 8 s.

The r1 verifier wrote its own script (`r1-verifier/vregress.py`) and ran 70 commands, main e6012517 against the branch
at 274d706c (`r1-verifier/regression-compare.txt`):

```
action rows: 58 of 58 the same once times and refs are masked; main's rows left unpaired: 0
SUMMARY: 70 commands; same 52, differ 18; branch slower than main by at most 0.93 s (wait-state: abx wait --ref e147 --state expanded | wait --ref e161 --state expanded)
```

The 18 that differ are 5 snapshots that lose the `sorted …` mark, the 4 removed commands, 8 usage or help texts that
no longer list the removed options, and one `text` after `back` to hist-b.html. That page came from Chrome's
back/forward cache on main and loaded again on the branch. Five alternating trials (`r1-verifier/bfcache-trials.txt`)
show both outcomes on both builds:

```
trial 0 main   back exit=0 ['url=http://127.0.0.1:8790/hist-b.html title=History B'] ['navigation type: back_forward']
trial 0 branch back exit=0 ['url=http://127.0.0.1:8790/hist-b.html title=History B'] ['navigation type: navigate (restored from the back/forward cache)']
```

### Integration

`stealth-check/t_abx.py` on the fix, screen locked (`r1-coder/integration.txt`):

```
SUMMARY: 300 PASS, 0 FAIL, 20 not exercised, 1555 INFO; exit 0
```

Main's last full run (#456, r2-verifier, 1fffd083) reported `308 PASS, 0 FAIL, 23 not exercised`. The names that
differ between the two runs are the nine removed checks, the two new-tab focus lines of `check_tabs` and the seven
renamed checks, which pass.

The r1 verifier's run at 274d706c (`r1-verifier/integration.txt`) gave `SUMMARY: 299 PASS, 1 FAIL, 20 not exercised,
1555 INFO; exit 1`. The one FAIL is a strip check (#182) that no line of the diff touches:

```
FAIL strip: `Dec 25`, past the viewport's right edge, is clicked after a sideways wheel: … exits open/snapshot/click=0/0/1 line1='error: not clickable (covered by div)' picked='8' wheel dx 470 -> 1940, dy 0 -> -695 mousedowns=[]
```

Run 3 more times with `t_abx.py --only check_strip`, it passed each time (`r1-verifier/strip-repeat-1.txt` to
`-3.txt`: `SUMMARY: 5 PASS, 0 FAIL, 0 not exercised, 1 INFO; exit 0`). By the flake rule that is a flake, filed as
#487.

### Merged with main

The gatekeeper merged origin/main (e6012517) into the branch. `DECISIONS.md` and the end of `ALL_CHECKS` in
`stealth-check/t_abx.py` conflicted, and the resolution keeps both sides. Main's two new checks call `check()` with their names as
text, so no index moves. `git show --remerge-diff` on the merge shows only the conflict markers removed from
`t_abx.py`, so the resolution removes and changes no test line. The full unit suite on the merge
(`rebased-tests.txt`):

```
1195 passed in 47.73s
exit=0
```

### The rewritten form check still guards `HOLDER_JS`

On a copy of e45bd795 whose `HOLDER_JS` reads `n.parentNode` and `e.shadowRoot` directly, `t_abx.py --only
check_table_sort` fails the form check and passes the rows check (`r1-coder/mutant-form-check.txt`):

```
'form': 'shadowRoot,shadowRoot', 'exits': [0, 1], … "error: CDPError: DOM.describeNode: Object id doesn't reference a Node"
'form': 'parentNode', 'exits': [0, 3], … 'error: page not responding (JS dialog open, or page hung) …'
SUMMARY: 1 PASS, 1 FAIL, 0 not exercised, 1 INFO; exit 1
```

### `ALL_CHECKS`

`r1-coder/relist.py` removed the nine names, moved the nine that ended the list into their slots, renamed seven, and
asserted that each of the 275 constant-index call sites reads its old name or its new one. Run again on
`r1-coder/t_abx.before-relist.py`, it gives a file identical to `t_abx.py` at e45bd795 (`r1-coder/relist.txt`).

## Deleted and changed tests

The tests commit (ddbb02dc) only adds lines. The fix commit (e45bd795) deletes and changes the lines below
(`r1-coder/tests-diff.txt`). "Removed behaviour" means the test or check covers only a command, option or output that
this PR removes. The r1 verifier ruled every one of them accepted in `DECISIONS.md` ("Ruling: the #461 removed and
changed test lines"). No commit after e45bd795 touches `abx/tests` or `t_abx.py` except the merge of main, whose
resolution only keeps both sides.

### Unit tests (`abx/tests`)

| test | change | reason |
|---|---|---|
| `test_forward.py`: `test_forward_loads_the_next_page_in_the_tab`, `test_forward_at_the_newest_page_exits_1_and_sends_nothing`, `test_forward_into_a_site_held_over_the_limit_is_refused_and_names_it`, `test_forward_out_of_a_held_site_loads_the_free_one_at_once_and_keeps_the_hold`, `test_forward_from_a_page_that_asks_before_leaving_hands_off_to_the_user`, `test_forward_with_dialog_accept_leaves_a_page_that_asks_before_leaving`, `test_no_entry_left_that_way_after_the_pacing_wait_loads_nothing[forward]` | deleted with the file | removed behaviour |
| `test_forward.py`: `test_no_entry_left_that_way_after_the_pacing_wait_loads_nothing[back]` | deleted with the file | moved to `test_back_close.py::test_back_loads_nothing_once_the_page_went_back_on_its_own_during_the_pacer_wait` (tests commit) |
| `test_tabs.py`: `test_tabs_lists_the_chain_root_first_with_the_current_tab_marked` (3 cases), `test_tabs_lists_the_tabs_a_chain_tab_opened_under_it_and_no_other`, `test_tabs_is_not_paced_and_sends_nothing_to_any_page`, with the `Browser` fake, `titled`, the `tabs` fixture, `CHAIN` and the `time` import | deleted | removed behaviour; the file's #34 and #146 tests stay |
| `test_wait_gone_url.py`: `test_wait_url_returns_once_a_pushstate_puts_the_text_in_the_url`, `test_wait_url_times_out_naming_the_url_the_tab_still_has`, `test_wait_url_reads_the_url_and_not_the_page_text`, `SORTED` | deleted | removed behaviour |
| `test_wait_gone_url.py`: `test_wait_needs_exactly_one_of_text_gone_and_url`, renamed `test_wait_needs_exactly_one_of_text_and_gone` | its three `--url` cases go; the module docstring drops `--url` | removed behaviour; `test_removed_commands.py` covers `--url` as a usage error |
| `test_wait_gone_url.py`: `test_the_action_log_row_of_a_wait_names_only_the_option_given` | its `--url` case goes | removed behaviour |
| `test_wait_state.py`: `test_wait_ref_value_returns_once_the_value_holds_the_text` (4 cases), `test_wait_ref_value_times_out_naming_the_value_the_node_has`, `test_wait_ref_value_is_not_the_name` | deleted | removed behaviour |
| `test_wait_state.py`: `test_ref_goes_with_exactly_one_of_state_and_value_and_nothing_else`, renamed `test_ref_goes_with_state_and_nothing_else` | its four cases with `--value` or `--url` go; the module docstring drops `--value` | removed behaviour; `test_removed_commands.py` covers both options as usage errors |
| `test_wait_state.py`: `test_the_action_log_row_of_a_ref_wait_names_the_ref_and_what_it_waited_for` | its `--value` case goes | removed behaviour; a frame ref's log row stays covered by `test_frames.py::test_action_log_row_names_the_ref` |
| `test_snapshot.py`: the #353 block (`table`, `page_sorts`, `test_the_sorted_columns_button_line_says_which_way`, `test_ascending_and_other_print_as_set`, `test_a_header_with_no_direction_prints_as_on_main`, `test_with_all_the_header_line_carries_the_sort`, `test_the_sort_comes_after_the_other_states`, `test_a_header_with_no_button_carries_the_sort_on_its_first_line_only`, `test_tab_reads_aria_sort_with_one_isolated_world_call_and_one_describe`, `test_cli_snapshot_reads_sorts_once_and_only_when_the_page_has_a_header`) and `ax_table.json` | deleted | removed behaviour |
| `test_snapshot.py`: `test_cli_snapshot_reads_rows_once_and_only_when_the_page_has_a_grid_or_table` | its fake tab's `sorts` stub goes | abx no longer calls `Tab.sorts` |

### Integration checks (`stealth-check/t_abx.py`)

| check | change | reason |
|---|---|---|
| the four `tabs:` checks (#350) and `check_tabs` | deleted | removed behaviour |
| the three `forward:` checks (#351) and `check_forward` | deleted | removed behaviour |
| `wait --url: …` (#348) | deleted | removed behaviour |
| `table sort: … no snapshot line says sorted before any click …` (#353) | deleted | removed behaviour |
| `tabs journey: four clicks on Next tab …` (#361) | no `abx tabs` after each step; each click's `url=` line must name the next chain page | kept behaviour, rewritten to read the act lines as the issue asks |
| `wait --gone: … starts while the overlay shows …` and the two `wait --gone/--url: …` checks (#348) | the `--url` half goes: the timeout check drops the `--url` timeout, the two-option usage case is `--gone` with `--text`, and the input check counts the `--gone` wait only | kept behaviour |
| `table sort: … the 10 Points values …` (#353) | the name stands alone (it named the deleted check's loads); the condition is unchanged | kept behaviour: the route the issue gives in place of the mark |
| `table sort: … in a <form> …` (#353), renamed `grid rows: … in a <form> …` | reads the row range of the Season scoring table and the Players grid where it read the mark; `table.html?form=` makes that table set `aria-rowcount` | kept behaviour: `HOLDER_JS` climbs out of a form whose controls shadow `parentNode` and `shadowRoot` |
| the three `wait --ref:` checks (#349) | the `--value SFO` wait, the `--value LAX` timeout and the "neither `--state` nor `--value`" wording go | removed behaviour; the `--state` halves stay |
| `ALL_CHECKS` | nine names go, seven are renamed, and the nine drag names that ended the list move to the freed slots | `r1-coder/relist.py` asserted that each of the 275 constant-index call sites reads the same name as before, or the rewritten check's new name (`r1-coder/relist.txt`) |

## Decisions made without you

Each is recorded in `DECISIONS.md` under the #461 entry.

- The nine `ALL_CHECKS` slots that the removed checks free take the nine drag names (#347) that ended the list, so
  only nine call sites change index. A full renumbering would touch 81 call sites, most of which the check-by-name
  PR (#480) also rewrites, and an open PR that appends names would merge cleanly but read shifted names. With the
  list's end changed, such a PR conflicts there.
- Two #353 checks stay, rewritten: the rows check proves the route the issue gives in place of the mark, and the
  form check now reads the row range, for which `table.html?form=` sets `aria-rowcount`.
- The tabs-journey chain check reads each click's `url=` line where it read the `(current)` marker of `abx tabs`.
- The pages and links only removed checks used are deleted.

## Follow-ups

This PR closes the follow-ups that concern only removed behaviour: the `abx tabs` nits (#377), the missing sort
state inside an iframe (#441) and the untested sort read in a shadow root (#443). The `forward` doc nits (#439) are
already closed. The removal also makes these findings of closed follow-ups moot:

- `wait --gone` and `--url` review nits (#436): `has` built under `--url` (RV-3), the `--url` half of the timeout
  quoting (RV-2), and the reason for the SUPPRESS note, a null `url` in a wait's log row (RV-4).
- `wait --ref` nits (#449): an empty `--value` that matches at once (V4), and the dangling "Both" in
  `DESIGN-abx.md` (R3).
- tabs-journey nits (#429): one of the three copies of the focus-sample read that N2 counts, the one in
  `check_tabs`.

## Unproven or not exercised

- The 20 focus and frontmost checks of the integration run: the screen was locked (`r1-coder/screen-state.txt`).
- No integration run on the merged code. The last full run is the r1 verifier's at 274d706c, before the merge of
  main's #475 checks; those two checks have their own follow-up (#485).

## Nits

- `test_wait_gone_url.py`'s fake page text still ends in "Sort by price", and its log-row test's docstring still
  names a null `url` (C461-1). Both describe main's page; the assertions do not depend on them.
- No check or test loads `table.html` with `?sort=` any more, so its handler at `stealth-check/www/table.html:57` and
  `:121` is dead fixture code (V461-1).
- The r1 reviewer found that this report and the PR body still called the test-line ruling pending (R461-1). Both now
  point at the ruling in `DECISIONS.md`.

## Deferred

Nothing. No `should-fix` finding is open, and the only `not-exercised` items are the focus checks the locked screen
forced.

## Gates

`r1-gatekeeper/gates.txt`: `gate.py` gives `pass` (exit 0) for the r1 coder, verifier and reviewer verdicts, with no
blocking or should-fix finding and no failed check.

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (20 NOT-EXERCISED lines)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: test_removed_commands.py on main's code at the tests commit ddbb02dc: 6 failed (abx accepted forward, tabs, wait --url and wait --ref --value; the two-option cases gave argparse's 'not allowed with' message), 1222 passed | pass | `r1-coder/red.txt` |
| full unit suite on the fix (working tree identical to e45bd795): 1189 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py on the fix, CDP 9335 / web 8771, screen locked: SUMMARY: 300 PASS, 0 FAIL, 20 not exercised, 1555 INFO; exit 0. Against main's last full run (456 r2-verifier at 1fffd083, 308 PASS, 0 FAIL, 23 not exercised): the nine removed names and check_tabs's two new-tab focus lines are gone, and the seven renamed checks pass | pass | `r1-coder/integration.txt` |
| focus and frontmost checks of the integration run (20 NOT-EXERCISED lines) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow, so the run records them as NOT-EXERCISED |
| tests diff from the tests commit (git diff ddbb02dc e45bd795 -- abx/tests stealth-check/t_abx.py): it removes and changes only the lines listed with a reason in REPORT.md 'Deleted and changed tests', which await the r1 verifier's ruling | pass | `r1-coder/tests-diff.txt` |
| issue proof: forward, tabs, wait --url and wait --ref --value each exit 2 with argparse's own message on the branch (invalid choice: 'forward' / 'tabs'; one of the arguments --text --gone --state is required; unrecognized arguments: --url / --value), before any run starts | pass | `r1-coder/usage.txt` |
| issue proof: no handler code remains: rg for cmd_forward, cmd_tabs, step_history, history_entry, has_value, SORTS, HEADERS, sorts, aria-sort, --url, --value, "forward", "tabs" and location(0) in abx/abx/ finds nothing (exit 1); the same pattern on main finds 37 lines in cli.py and page.py | pass | `r1-coder/no-handler-grep.txt` |
| issue proof, main-vs-branch regression: the same 45 commands on main's pages, main 8cd9cdc3 then the branch, CDP 9340 / web 8790: 37 same (back in history and out of an adopted tab, wait --text, wait --gone, wait --ref --state, the table's open, clicks and text), 3 differ only by the sorted mark, 4 are the removed commands (main exit 0, branch exit 2), 1 is a usage error whose message no longer lists --url and --value; 0 other differences; the branch was at most 2.74 s slower on one command (wait --gone on an overlay that lasts a random 3 to 8 s) | pass | `r1-coder/regression-compare.txt` |
| the rewritten form check guards HOLDER_JS: on a mutant of e45bd795 whose HOLDER_JS reads n.parentNode and e.shadowRoot directly, `t_abx.py --only check_table_sort` fails it (shadowRoot form: snapshot exit 1 CDPError; parentNode form: exit 3 page not responding) while the rows check passes | pass | `r1-coder/mutant-form-check.txt` |
| ALL_CHECKS: relist.py on t_abx.before-relist.py removes 9 names, moves the 9 that ended the list into their slots, renames 7, asserts that each of the 275 constant-index call sites reads its old name or its new one, and gives a file identical to t_abx.py at e45bd795; test_it_check_ids, test_it_coverage and test_it_status pass | pass | `r1-coder/relist.txt` |
| skill text: skills/browser/SKILL.md goes from 8581 to 8216 words (333 removed, 11 added) | pass | `r1-coder/skill-words.txt` |

Nits:
- **C461-1** The fake page text SEARCHING and RESULTS still ends in 'Sort by price', which spinner.html no longer shows, and the log-row test's docstring still names a null url. Both describe main's page and reason; neither affects what the tests assert. Left as is to keep the changed test lines to what the removal needs. — abx/tests/test_wait_gone_url.py at e45bd795

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (20 NOT-EXERCISED lines, each `screen locked (frontmost=loginwindow)`)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 274d706c: `cd abx && uv run pytest -q -n 12` gives 1189 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at HEAD 274d706c (CDP 9335, web 8771, screen locked, load 3.30 at the start): SUMMARY 299 PASS, 1 FAIL, 20 not exercised, 1555 INFO; exit 1. The one FAIL is `strip: Dec 25, past the viewport's right edge` (#182: `error: not clickable (covered by div)`), which no line of the diff touches; repeated 3 times with `--only check_strip` (load 10.2 to 10.9) it passes 3 of 3 (strip-repeat-1/2/3.txt), so it is a flake by the SKILL.md rule and has no open flake issue (proposed in new_issues). Every other check passes, including the seven rewritten ones | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks of the integration run (20 NOT-EXERCISED lines, each `screen locked (frontmost=loginwindow)`) | not-exercised | screen locked: screen-state.txt reads com.apple.loginwindow, so t_abx.py records the 20 focus and frontmost lines as NOT-EXERCISED |
| tests-untouched diff: `git log -p --first-parent --no-merges ddbb02dc..HEAD -- abx/tests stealth-check/t_abx.py` (no merge commit): the tests commit only adds lines; every line e45bd795 removes or changes is ruled accepted in DECISIONS.md ('Ruling: the #461 removed and changed test lines'). An independent ast pairing of every ALL_CHECKS[n] call site before and after e45bd795 (vcheckids.py, check-ids.txt) finds 283 reading the same text, 3 reading a rewritten name, and only the removed checks' call sites gone | pass | `r1-verifier/tests-diff.txt` |
| issue proof: `abx forward`, `abx tabs`, `abx wait --url …` (alone, with --text, with --gone), `abx wait --ref e12 --value …` (alone, with --state), `abx wait --value …`, `forward --dialog accept`, `tabs --help` and `forward --help` each exit 2 on the branch with argparse's own message (`invalid choice`, `one of the arguments --text --gone --state is required`, `unrecognized arguments`); on main the same commands run (exit 0 or 1) | pass | `r1-verifier/usage.txt` |
| issue proof: no handler code remains: rg for cmd_forward, cmd_tabs, step_history, history_entry, has_value, SORTS, HEADERS, sorts(, aria-sort, "--url", "--value", "forward", "tabs", location(0)/location(wait in abx/abx/ finds nothing (exit 1; 29 lines on main); abx/tests/CONTRACT.md, SKILL.md, README.md and DESIGN-abx.md name none of the five | pass | `r1-verifier/no-handler-grep.txt` |
| issue proof, main-vs-branch regression (own script vregress.py, written apart from r1-coder/regress.py): 70 commands on main's pages, main e6012517 then the branch 274d706c, each on a fresh throwaway Chrome (CDP 9341, web 8790): back in history (also from the middle with newer entries, and at the root tab's oldest entry), back out of two adopted tabs, wait --text (page, late frame, timeout), wait --gone (overlay, timeout, absent), wait --ref --state (disabled, enabled, expanded, collapsed timeout, stale ref after reload), snapshot/--all/--find and text on the sortable table and the two form loads. With refs, page times and screenshot paths masked: 52 same; 5 differ only by the `sorted …` mark; 4 are the removed commands (main exit 0, branch exit 2); 8 usage or help texts that no longer list the removed options; 1 is `text` after `back`, where main's hist-b came from Chrome's back/forward cache and the branch's loaded again. Five alternating trials each (bfcache-trials.txt) show both outcomes on both builds (main 3 of 5 restored, branch 2 of 5), so that row is Chrome's cache, not the branch. All 58 action-log rows of kept commands match main's. The branch is at most 0.93 s slower on one command (wait --ref --state expanded, whose end follows a 4 s page timer from the click) | pass | `r1-verifier/regression-compare.txt` |
| issue proof: PR #486 closes #377, #441 and #443 (closingIssuesReferences), says #439 is already closed (it is), and names the moot findings of #436, #449 and #429 under Blast Radius | pass | `r1-verifier/pr-closes.txt` |

Nits:
- **V461-1** No check or test loads table.html with `?sort=` any more: the form check that used `&sort=points` now reads the row range. The parameter's handler is dead fixture code the issue's 'prefer deletions' would remove. — rg -n 'sort=' stealth-check/t_abx.py abx/tests/ finds only the two `wait --url sort=price` usage cases in test_removed_commands.py

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 5c585a22: cd abx && uv run pytest -q -n 12 gives 1189 passed, exit 0 | pass | `r1-review/unit.txt` |
| no shipped doc, abx module or t_abx.py line names a removed command, option or the sorted mark (grep exits 1) | pass | `r1-review/leftovers.txt` |
| ALL_CHECKS: against the base 8cd9cdc3, only the removed, moved (drag) and rewritten names change index; every other index reads the same name | pass | `r1-review/all-checks-index.txt` |

Nits:
- **R461-1** REPORT.md and the PR body still say the deleted and changed test lines await the r1 verifier's ruling, and list it under 'Unproven or not exercised'. The ruling is in DECISIONS.md:5372 ('Ruling: the #461 removed and changed test lines ... accepted'). A reader of the report sees an open gate that is closed. — leftovers.txt (grep of REPORT.md and DECISIONS.md)
