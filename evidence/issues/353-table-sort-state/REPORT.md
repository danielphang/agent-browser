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

`SORTED_JS` reads `parentNode` and `shadowRoot` through the getters on `Node.prototype` and `Element.prototype`
(fix wave rf1, finding V353-1). A `<form>` answers to its controls' names ahead of its own properties, in the abx
world too (`rf1-coder/repro/shadow-probe.txt`). Before the fix, a sorted table inside a form with a control named
`parentNode` hung the tab, and one inside a form with two controls named `shadowRoot` failed the snapshot.
`table.html?form=<name>,<name>` puts the table in a form holding a hidden input of each name, and `?sort=<key>`
sorts the table by that column on load.

## Proof

- Integration checks 294 and 295, 3 of 3 fresh loads of table.html: no line says sorted before a click; after one
  click on the Points button only that line says `sorted ascending`, after the second `sorted descending`; the
  Points values `text` prints rise, then fall (`rf1-coder/integration.txt`).
- Integration check 296: table.html sorted by Points on load, inside a form with two hidden inputs named
  `shadowRoot`, then inside one with an input named `parentNode`. Each snapshot exits 0, and only the Points button
  line says `sorted ascending` (`rf1-coder/integration.txt`). Before the fix the same check failed with exit 1
  (`DOM.describeNode: Object id doesn't reference a Node`), then exit 3 (`page not responding`)
  (`rf1-coder/red-check.txt`).
- The verifier's reproduction, `clobber-parent.html` in 3 fresh Chromes: the snapshot exits 0 in 0.13 to 0.14 s and
  the page answers afterwards, on main and on the branch (`rf1-coder/repro/clobber-parent-after.txt`). Before the
  fix the branch exited 3 after 16.15 s and the tab stayed hung (`r1-verifier/repro/clobber-parent-x3.txt`).
- One snapshot of table.html makes 9 CDP calls on main (4 isolated-world) and 12 on the branch (5 isolated-world and
  one `DOM.describeNode`); slider.html, with no header, makes 9 on both (`r1-coder/calls-main.txt`,
  `r1-coder/calls-branch.txt`). The fix wave leaves `Tab.sorts` unchanged.
- 8 unit tests on a real Chrome 159 capture of table.html fail before the change and pass after (`r1-coder/red.txt`,
  `rf1-coder/unit.txt`).

## Decisions made without you

Recorded in `DECISIONS.md` under #353: the state goes on the first line listed inside an unlisted header; the read
adds one `DOM.describeNode` after the isolated-world script, because a script cannot return the backend ids the
snapshot matches on; headers inside iframes print as on main; only lower-case values print. The fix wave's entry
records three more: the getters keep the climb and its one describe; `Tab.sorts` gets no check for a script that
throws (nit V353-2), since no page found makes it throw; check 296 sorts the table with the page's own script,
because `abx click` inside such a form hangs the page on main too.

## Unproven or not exercised

- 23 focus and frontmost checks: not exercised, screen locked (`rf1-coder/screen-state.txt`). The diff touches no
  launch or focus code.
- An `abx click` on a button inside a form with a control named `parentNode` leaves the page hung, on main and on
  the branch (`rf1-coder/repro/click-hang-main.txt`). The click path's own scripts climb `parentNode`. The fix wave
  proposes a new issue for it.
- The r1 coder's full integration run failed one check, the #34 wait-popup check (known flake, #149). It passed 3 of
  3 alone on the same ports (`r1-coder/flake34/repeats.txt`).
- Headers inside iframes, and capitalised `aria-sort` values (coder nits C353-1, C353-3). A script that throws fails
  the snapshot (nit V353-2), and a 16 000-element page with two sorted tables takes about 0.1 s more to snapshot
  (nit V353-3).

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

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 93f3d246: 1107 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 93f3d246, lane A ports 9344/8783, screen locked: 292 PASS, 0 FAIL, 23 not exercised (all 23 lock-forced), exit 0 | pass | `r1-verifier/integration.txt` |
| issue proof (Done-when 1), integration check 294: on 3 of 3 fresh loads of table.html no line says sorted before a click; after one click only `button "Points"` says `sorted ascending`; after the second only it says `sorted descending`; 8 of 8 commands exit 0 per load | pass | `r1-verifier/integration.txt` |
| issue proof, integration check 295: on each load the Points values `text` prints rise after the first click and fall after the second, so the page sorted as the snapshot says | pass | `r1-verifier/integration.txt` |
| issue proof (Done-when 3), CDP calls of one snapshot, rerun of the coder's calls.py: table.html makes 9 calls on main 260204a3 code (4 isolated-world) and 12 on the branch (5 isolated-world, 1 DOM.describeNode), one extra isolated-world call; slider.html (no header) makes 9 on both; main prints no sort state, the branch prints sorted ascending/descending on the Points button and on a shadow-root header | pass | `r1-verifier/calls-branch.txt` |
| main-vs-branch regression run on ordinary pages, a fresh throwaway Chrome per case (abx open + snapshot via the CLI): table.html, clobber-parent2.html and clobber-host.html print the same lines on main and on the branch and the page answers afterwards on both; big.html (two sorted tables 16 000 elements apart) prints the same apart from `(sorted ascending)` on Rank, 5 snapshots each: main 1.83-1.94 s, branch 1.97-2.05 s. The clobber-parent.html cases in the same file are finding V353-1's reproduction, not this check | pass | `r1-verifier/repro/clobber.txt` |
| tests-untouched: no commit after the tests commit 06a01e26 touches abx/tests or stealth-check/t_abx.py, no merge commits; the tests commit and the branch as a whole only add test lines (8426+163+39 added, 0 removed), so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-diff.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); t_abx.py reported 23 checks NOT-EXERCISED, every one naming the locked screen. The diff touches no launch or focus code. |

Findings:
- **V353-1** (blocking) SORTED_JS climbs the tree with `n.parentNode`, a property a page can shadow: a <form> exposes its controls by name and overrides built-ins, so inside `<form><input name=parentNode>...</form>` `form.parentNode` is the input and `input.parentNode` is the form again. When the form holds a table whose headers set aria-sort (any two, `none` included), `holds` never ends: the isolated-world script loops on the page's main thread for good. Measured 3 of 3 on clobber-parent.html (table.html wrapped in such a form): the branch's `abx snapshot` exits 3 after 16.15 s with `error: page not responding (JS dialog open, or page hung)`, and the page's main world still does not answer 60 s later, so the user's tab stays frozen after abx exits. Main 260204a3 snapshots the same page in 0.13 s, exit 0, and the page answers at once. Severity (a): main does better than the branch on the same reproduction. The frozen page is also page-visible (its timers and input stop), and abx blames the page for a hang it caused. — repro/clobber-parent-x3.txt (3 of 3 main vs branch, liveness at +5 s and +60 s); repro/clobber.txt (first run); repro/clobber-parent.html; repro/run.py

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| new integration check 296 (added lines only, test commit 9c6c95fa): table.html sorted by Points on load, inside a form with two hidden inputs named shadowRoot, then one named parentNode. Without the fix it fails (red-check.txt: snapshot exit 1 `DOM.describeNode: Object id doesn't reference a Node`, then exit 3 `page not responding`); with the fix, run alone with checks 294 and 295, 3 PASS 0 FAIL: both snapshots exit 0 and only `button "Points"` says `sorted ascending` | pass | `rf1-coder/green-check.txt` |
| full unit suite with the fix: 1107 passed, exit 0 (includes the test pinning Tab.sorts to one isolated-world evaluate then one DOM.describeNode, and test_allowlist.py) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py with the fix, lane A ports 9344/8783, screen locked: 293 PASS, 0 FAIL, 23 not exercised (every one names the locked screen), exit 0 | pass | `rf1-coder/integration.txt` |
| issue proof, checks 294 and 295 in that run: on 3 of 3 fresh loads of table.html no line says sorted before a click, only the Points button says `sorted ascending` after one click and `sorted descending` after two, 8 of 8 commands exit 0, and the Points values `text` prints rise then fall; check 296 passes in the same run | pass | `rf1-coder/integration.txt` |
| main-vs-branch rerun of finding V353-1's reproduction, the verifier's run.py on clobber-parent.html, 3 fresh Chromes per side: main and branch each exit 0 in 0.13-0.14 s and the page's main world answers afterwards (before the fix the branch exited 3 after 16.15 s, 3 of 3) | pass | `rf1-coder/repro/clobber-parent-after.txt` |
| main-vs-branch regression run, a fresh throwaway Chrome per case, open + snapshot of table.html, table.html?form=parentNode&sort=points, table.html?form=shadowRoot,shadowRoot&sort=points and table.html?form=parentNode: every snapshot exits 0 in 0.13-0.15 s on both sides and the page answers afterwards; the branch prints the same Points line as main plus `(sorted ascending)` on the two sorted pages | pass | `rf1-coder/repro/main-vs-branch.txt` |
| tests-untouched: since the tests commit 06a01e26 the branch's commits change abx/tests and stealth-check/t_abx.py only in 9c6c95fa, with 10 added lines and none removed or changed; no merge commits | pass | `rf1-coder/tests-diff.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); t_abx.py reported 23 checks NOT-EXERCISED, each naming the locked screen. The diff touches no launch or focus code. |
