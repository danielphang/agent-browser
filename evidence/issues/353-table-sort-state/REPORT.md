# #353: the snapshot says which way a table column is sorted

## What changed

A column or row header whose `aria-sort` is `ascending`, `descending` or `other` now adds `sorted <value>` to the
states of the line the snapshot shows for it. With `--all` that is the header's own line. Otherwise it is the first
line listed inside the header, usually its sort button: `- button "Points" (sorted descending) [e27]`. `none`, a
missing attribute, any other value, and `aria-sort` on any other role print nothing, as on main.

Chrome's AX tree carries no sort state (`r1-coder/capture.txt`). When the AX tree has a column or row header,
`Tab.sorts` runs one script in the abx isolated world (`SORTED_JS`) that returns the deepest node holding every
element with `aria-sort`, open shadow roots included, then reads their values with one `DOM.describeNode` of that
node. No new CDP method. `skills/browser/SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (B13) and `DECISIONS.md` describe
it. The new fixture `stealth-check/www/table.html` lists 120 players, 10 to a page, with a sort button in each
sortable header; #354 adds its grid to the same page.

## Proof

- Integration checks 294 and 295, 3 of 3 fresh loads of table.html: no line says sorted before a click; after one
  click on the Points button only that line says `sorted ascending`, after the second `sorted descending`; the
  Points values `text` prints rise, then fall (`r1-coder/integration.txt`).
- One snapshot of table.html makes 9 CDP calls on main (4 isolated-world) and 12 on the branch (5 isolated-world and
  one `DOM.describeNode`); slider.html, with no header, makes 9 on both (`r1-coder/calls-main.txt`,
  `r1-coder/calls-branch.txt`).
- 8 unit tests on a real Chrome 159 capture of table.html fail before the change and pass after (`r1-coder/red.txt`,
  `r1-coder/unit.txt`).

## Decisions made without you

Recorded in `DECISIONS.md` under #353: the state goes on the first line listed inside an unlisted header; the read
adds one `DOM.describeNode` after the isolated-world script, because a script cannot return the backend ids the
snapshot matches on; headers inside iframes print as on main; only lower-case values print.

## Unproven or not exercised

- 23 focus and frontmost checks: not exercised, screen locked (`r1-coder/screen-state.txt`). The diff touches no
  launch or focus code.
- The full integration run failed one check, the #34 wait-popup check (known flake, #149). It passed 3 of 3 alone on
  the same ports (`r1-coder/flake34/repeats.txt`).
- Headers inside iframes, and capitalised `aria-sort` values (coder nits C353-1, C353-3).

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite: 1107 passed, on the tree committed as 9ea84eca (run before the commit, no code edits after); the 4 test files that read SKILL.md pass again after its later serial-comma edit (unit-skill-docs.txt) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at 9ea84eca, lane A ports 9343/8781, screen locked: 291 PASS, 1 FAIL, 23 not exercised (every one lock-forced), exit 1. The FAIL is the #34 wait-popup check (known flake, #149/#340; new tab=False, waitpopup.html has no header so the diff makes no extra call there); check_wait_popup alone on the same ports passed 3 of 3 (flake34/repeats.txt, load { 4.27 6.17 5.64 } to { 3.98 5.94 5.57 }) | pass | `r1-coder/integration.txt` |
| issue proof, check 294: on 3 of 3 fresh loads of table.html (sort0, sort1, sort2) no snapshot line says sorted before a click; after one click on the Points button only `button "Points"` says `sorted ascending`; after the second only it says `sorted descending`; all 8 commands per load exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, check 295: on each load the 10 Points values `text` prints rise after the first click ([0, 0, 2, 2, 4, 6, 8, 10, 10, 12]) and fall after the second ([80, 78, 78, 78, 76, 76, 74, 72, 72, 70]): the page sorted the way the snapshot says | pass | `r1-coder/integration.txt` |
| issue proof, unit: 8 new tests in test_snapshot.py (real Chrome 159 AX capture of table.html plus a fake aria-sort read: the Points button line, ascending/other, none/missing/unknown value/non-header print as on main, --all puts it on the header line, after the other states, first line only for a header without a button, Tab.sorts sends one isolated-world call then one DOM.describeNode, cmd_snapshot reads once and not at all with no header) fail before the implementation (8 failed, 1099 passed) and pass after | pass | `r1-coder/red.txt` |
| issue proof and main-vs-branch regression run, same pages in one throwaway Chrome: a snapshot of table.html makes 9 CDP calls on main 260204a3 (4 isolated-world) and 12 on the branch (5 isolated-world, 1 DOM.describeNode): one extra isolated-world call; slider.html (no header) makes 9 on both; main prints no sort state anywhere, the branch prints `sorted ascending` / `sorted descending` on the Points button after one and two clicks, and the header lines are otherwise identical (calls-main.txt) | pass | `r1-coder/calls-branch.txt` |
| the read in real Chrome beyond table.html: a sorted header in an open shadow root prints (`button "Wins" (sorted ascending)`, describe answer 528 bytes) alone and together with the light-DOM table (both print, describe answer 38839 bytes from their common ancestor) | pass | `r1-coder/calls-branch.txt` |
| premise: Chrome 159's AX node for the sorted Points columnheader carries only readonly and required, no sort property; the page's own aria-sort read descending (capture.txt) | pass | `r1-coder/capture.txt` |
| tests-untouched: `git diff 06a01e26 -- abx/tests stealth-check/t_abx.py` is empty at 9ea84eca; the tests commit removes no line (git show --numstat 06a01e26: 0 removed) | pass | `r1-coder/tests-diff.txt` |
| allowlist: abx/abx/*.py names the same CDP methods as main 260204a3 (test_allowlist.py passes in unit.txt); the probe's B3 check saw 0 foreign stack frames on the three table.html loads | pass | `r1-coder/cdp-methods.txt` |
| docs: SKILL.md lists the sort state with the snapshot states and says where it prints; DESIGN-abx.md describes the read and the line; TELLS.md B13 names the new DOM.describeNode use; DECISIONS.md records four choices | pass | `r1-coder/code-and-docs-diff.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); 23 checks reported NOT-EXERCISED by t_abx.py. The diff touches no launch or focus code. |
