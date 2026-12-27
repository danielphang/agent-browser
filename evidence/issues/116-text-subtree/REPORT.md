# #116 `text <ref>` prints the visible text of one element

Sections follow the rounds in order. The tables under Checks come from each round's `verdict.json`, printed by
`report.py`.

## What changed

`abx text <ref>` (`e12`, or `f2e5` in an iframe) prints the visible text of that element and everything inside it,
and no other text of the page. On main, `text` took no ref, so an agent that needed one region of a long page raised
`--max` to 40000 (~/.abx/runs/2026-12-03/actions.jsonl, rows 31 and 33).

- The page's text reader becomes `SUBTREE_TEXT_JS` in `abx/abx/page.py`, a function of its root. `TEXT_JS` calls it
  on the document, so plain `text` and `wait --text` read the page as before. On a node it gives that node's own text
  by the rule it already gave a node in a shadow root, then the text of each open shadow root inside it. A hidden
  element gives no text, and a StaticText ref (a text node) gives its own line.
- `cmd_text` in `abx/abx/cli.py` reads the ref's node with `Tab.call` in its own frame's document, then checks the ref
  (`check_ref`). A load before or during the read gives `error: stale ref, run snapshot` and no text. `--max` cuts
  the element's text as it cuts the page's.
- A node the page removed gives the same stale-ref error (fix wave rf1). Chrome resolves a removed node's backend id
  until it collects the node, so the reader returns null for a node that is not `isConnected`, and `cmd_text` turns
  null into the error.
- No CDP method is added: `Tab.call` sends `Page.createIsolatedWorld`, `DOM.resolveNode` and
  `Runtime.callFunctionOn`, as `click` and `type` do.
- Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, and a `DECISIONS.md` entry for the choices below.

## Decisions made without you

Recorded in `DECISIONS.md`, entry "`text <ref>` prints the visible text of one element".

- A hidden element prints no text and exits 0. Chrome's `innerText` on an element that is not rendered returns its
  hidden text too.
- An iframe inside the element is not read. `SKILL.md` says so.
- The ref is checked once, after the read.
- The reader skips the `isConnected` test on the document, so plain `text` and `wait --text` read the page as before
  (`DECISIONS.md`, entry "`text <ref>` of a node the page removed is a stale ref").

## Proof

- **Red before the change.** The tests commit `f2113117` adds 8 cases to `abx/tests/test_stale_ref.py`. Before the
  implementation all 8 fail with `abx: error: unrecognized arguments` (`r1-coder/red.txt`).
- **The issue's unit proof.** At `6e8517a2` the 8 cases pass (`r1-coder/proof-unit.txt`): a page ref and a frame ref
  each print their own node's text, `--max 6` prints `Cancel` and `… truncated (8 more chars; use --max)`, and a ref
  from a replaced document, a load just before the read and a removed node each give the stale-ref error with no
  text. The full unit suite passes, 1402 tests (`r1-coder/unit.txt`).
- **Real Chrome.** The full integration run at `6e8517a2` gives `SUMMARY: 312 PASS, 0 FAIL, 20 not exercised, 1632
  INFO; exit 0` (`r1-coder/integration.txt`, line 1968 of the full file). The new checks on
  `stealth-check/www/region.html` and `frames.html` pass (lines 173 and 174):
  `outs=[(0, 'ok\n2 tee times found\n7:05 AM Front nine\n'), (0, 'ok\n7:05 AM Front nine\n')]` and
  `hidden=(0, 'ok\n\n') reload exit=0 stale=(1, 'error: stale ref, run snapshot …') frame ref=f2e3 text=(0, 'ok\ncross frame button\n')`.
  The page-text checks that share the reader pass too: `text` (line 58), the #167 frames and shadow checks (lines
  160, 171 and 172), and the #278 and #301 frame text checks (lines 164 and 168).
- **The checks catch a plain `innerText` read.** With the node's own text read as `this.innerText`, both #116 checks
  fail (`r1-coder/mutant-innertext.txt`): the hidden region printed `2 tee times found` and `Sold-out tee time`, and
  the StaticText ref printed nothing.
- **Tests after the tests commit.** `git diff f2113117 -- abx/tests stealth-check/t_abx.py` is empty
  (`r1-coder/tests-untouched.txt`).

### Fix wave rf1: a node the page removed

The r1 verifier found that `text <ref>` of an element the page removed printed `ok` and no text, exit 0 (finding V1,
`r1-verifier/removed-summary.txt`).

- **Reproduced before the fix.** At `4750ceab`, after the page removed a region, all 8 `text` reads of the region and
  of a button in it printed `ok` and no text (`rf1-coder/v1-before.txt`, rows from `rf1-coder/v1-summary.txt`):
  `text e7 -> exit=0 'ok' text=[]` and `text e10 -> exit=0 'ok' text=[]`, while `click e10` gave
  `error: stale ref, run snapshot`.
- **Fixed.** On the fix, all 24 reads after removal in 3 fresh loads exit 1 with the stale-ref error, and the 6 reads
  before removal still print the region's rows (`rf1-coder/v1-after.txt`, `rf1-coder/v1-summary.txt`):
  `text e208 -> exit=0 'ok' text=['Kept row one', 'Kept row two']`, then after Remove kept
  `text e208 -> exit=1 'error: stale ref, run snapshot' text=[]`.
- **New tests, red then green.** A unit case whose removed node still resolves fails before the fix and passes after
  it (`rf1-coder/red-unit.txt`, `rf1-coder/green-unit.txt`: 9 passed). The new integration check
  `check_text_ref_removed` removes the Results region of `region.html`, which keeps it in a variable. Before the fix it
  failed with `outs=[(0, 'ok\n\n'), (0, 'ok\n\n')]` (`rf1-coder/red-integration-only.txt`). On the fix it passes,
  and so do both earlier #116 checks: `SUMMARY: 3 PASS, 0 FAIL, 0 not exercised, 2 INFO; exit 0`
  (`rf1-coder/integration-only.txt`).
- **Plain text unchanged.** Plain `text`, `text --max 50` on 9 local pages and three `wait` reads on `region.html`
  give the same output on main `53f51f9d` and on the fix, apart from screenshot paths: `lines differing: 0`
  (`rf1-coder/regress-diff.txt`). The full unit suite passes, 1403 tests (`rf1-coder/unit.txt`).
- **Tests after the tests commit.** The fix wave adds 32 test lines and removes or changes none
  (`rf1-coder/tests-untouched.txt`: `removed lines: 0`).

### The full integration run on the removed-node fix (verifier r2)

The full integration run on the removed-node fix (`c185fdcd`, run by the r2 verifier) gives `SUMMARY: 313 PASS, 0
FAIL, 20 not exercised, 1637 INFO; exit 0` (`r2-verifier/integration.txt`, line 1974 of the full file). All three #116
checks pass (lines 173 to 175). The removed-node check reads the Results region after Remove results takes it out of
`region.html`: `refs=['e380', 'e384'] outs=[(1, 'error: stale ref, run snapshot\nscreenshot: …`. In the verifier's own
reproduction of the removed node, all 30 reads after a removal, in 3 fresh loads, exit 1 with `error: stale ref, run
snapshot` and print no text (`r2-verifier/removed-summary.txt`).

### The report catches up with that run (review r1, fix wave rvf1)

The reviewer found one should-fix (R1): this report still listed the full integration run on the removed-node fix as
not exercised, its Checks tables stopped at `rf1-coder`, and the PR body cited only the run at `6e8517a2`
(`r1-review/proof-lines.txt`). This fix wave (rvf1) regenerated the tables with `report.py`, dropped that line and
added the `c185fdcd` run to the PR body (`rvf1-coder/r1-before.txt`, `rvf1-coder/r1-after.txt`). It changes only
files under `evidence/`, so it ran no integration run of its own: no file outside `evidence/` differs from
`c185fdcd`, the commit the r2 run tested. The reviewer's two nits are under Nits.

### Review round 2 and the gatekeeper

The r2 reviewer read the diff at `e30d2b13` and found no blocking or should-fix finding (`r2-review/verdict.json`).
It checked the raw r2 integration run against `MANIFEST.tsv` (`r2-review/proof-lines.txt`). Only that review's own
evidence came after it.

The gatekeeper ran `gate.py` on every verdict (`gatekeeper/gates.txt`): the last verifier (`rvf1-verifier`) and the
last reviewer (`r2-review`) both gate `pass`. It reopened the raw r2 integration file: its sha256 is
`6755a16f…`, as in `MANIFEST.tsv`, line 1974 reads `SUMMARY: 313 PASS, 0 FAIL, 20 not exercised, 1637 INFO; exit 0`,
and all 20 NOT-EXERCISED lines say `screen locked`. `git merge origin/main` gave `Already up to date.` (origin/main
`53f51f9d` is in the branch), and the unit suite then passed: `1403 passed in 57.34s` (`gatekeeper/rebased-tests.txt`).
After the tests commit the branch adds 32 test lines and removes or changes none, so no test change needs a ruling
(`gatekeeper/tests-diff.txt`: `removed lines: 0; added lines: 32`).

## Deferred

None. The loop's blocking finding (V1) and should-fix finding (R1) are fixed and re-verified. The only item not
exercised is the focus checks that a locked screen forces, so no follow-up issue is filed.

## Not exercised

- The 20 focus and frontmost checks of each full integration run (r1 coder, r1 verifier, r2 verifier): the screen
  was locked (`screen-state.txt` in each of those round folders, `com.apple.loginwindow`). In each run's
  `integration.txt`, all 20 NOT-EXERCISED lines say `screen locked`.

## Nits

- `text` of a ref that `snapshot` lists but that has no box of its own prints `ok` and no text: an `option` of a
  closed select and a ListMarker (verifier nit N1, `r1-verifier/edges-br.txt`).
- The `this !== document` clause in `SUBTREE_TEXT_JS` exists for the wait unit tests' stand-in document, which has
  no `isConnected`; a real document's `isConnected` is true (verifier nit N2, `r2-verifier/verdict.json`).
- The docs say a load before or during the read gives `stale ref, run snapshot`. A load between `DOM.resolveNode` and
  `Runtime.callFunctionOn` would make abx print `error: Runtime.callFunctionOn: ...` with exit 1 and no text
  (reviewer nit R2, not reproduced).
- The unit tests' `FakeChrome` picks the text reader by the substring `"innerText" in fn`, which ties the 9 text
  cases to the reader's code (reviewer nit R3, `abx/tests/test_stale_ref.py:130`).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks in that run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| new unit tests red before the implementation, at the tests commit f2113117: 8 failed, each SystemExit 2 'unrecognized arguments' (text took no ref) | pass | `r1-coder/red.txt` |
| unit suite at 6e8517a2 (implementation and docs): cd abx && uv run pytest -q -n 12 (1402 passed) | pass | `r1-coder/unit.txt` |
| issue's proof, unit: the 8 text_of cases in abx/tests/test_stale_ref.py pass (page and frame ref print their own node's text, --max cut, replaced document, load just before the read, removed node) | pass | `r1-coder/proof-unit.txt` |
| integration: full stealth-check/t_abx.py at 6e8517a2, CDP 9335, web 8771 (312 PASS, 0 FAIL, 20 not exercised, exit 0), both 'text <ref>: ... (#116)' checks PASS | pass | `r1-coder/integration.txt` |
| integration: focus and frontmost checks in that run | not-exercised | screen locked: screen-state.txt shows frontmost com.apple.loginwindow; integration.txt has 20 NOT-EXERCISED lines, each 'screen locked' |
| the #116 checks fail when the node's own text is read as this.innerText (hidden region printed 'Sold-out tee time', StaticText ref printed nothing) | pass | `r1-coder/mutant-innertext.txt` |
| tests diff after the tests commit f2113117: git diff f2113117 -- abx/tests stealth-check/t_abx.py is empty; no merge commits | pass | `r1-coder/tests-untouched.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks in that run"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 4805fb2b: cd abx && uv run pytest -q -n 12 (1402 passed, exit 0) | pass | `r1-verifier/unit.txt` |
| tests untouched after the tests commit f2113117: no merge commits, git log -p --first-parent --no-merges f2113117..HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit removes or changes no line of main's tests (0 '-' lines vs 53f51f9d), so nothing needs a DECISIONS.md ruling | pass | `r1-verifier/tests-untouched.txt` |
| integration: full stealth-check/t_abx.py at 4805fb2b, CDP 9335, web 8771 (SUMMARY: 312 PASS, 0 FAIL, 20 not exercised, 1632 INFO; exit 0), both 'text <ref>: ... (#116)' checks PASS (lines 173-174); every NOT EXERCISED line says screen locked | pass | `r1-verifier/integration.txt` |
| integration: focus and frontmost checks in that run | not-exercised | screen locked: screen-state.txt shows frontmost com.apple.loginwindow (loadavg.txt beside it) |
| issue's proof end to end on local pages, own run (throwaway Chrome on 9340, server on 8785): region.html Results ref prints '2 tee times found' and '7:05 AM Front nine' only; its shadow StaticText ref prints that line alone; --max 10 cuts it with the truncation line; hidden region prints no text, exit 0; after a reload the ref gives 'error: stale ref, run snapshot', exit 1; frames.html same-origin (f1) and cross-site (f2) button refs print their own text | pass | `r1-verifier/proof-br.txt` |
| main-vs-branch regression, same reproduction: main 53f51f9d answers every `text <ref>` of proof.py with exit 2 'unrecognized arguments' (proof-main.txt, 7 of 7) and prints the same plain `text` of region.html; plain `text`, `text --max 50` on 9 local pages and three `wait --text/--gone` on region.html give identical output on main and branch apart from one screenshot path (regress-diff.txt; regress-br.txt, regress-main.txt) | pass | `r1-verifier/regress-diff.txt` |
| no new CDP method or tell: `text <ref>` on a page ref, same-origin, cross-site and third frame refs and a StaticText frame ref sends only Target.getTargets, Target.attachToTarget, Page.createIsolatedWorld, Runtime.evaluate, DOM.resolveNode, Runtime.callFunctionOn, all on the allowlist, no Accessibility read; plain `text` sends the same method sequence on main and branch | pass | `r1-verifier/cdp-allowlist-check.txt` |

Findings:
- **V1** (blocking) `text <ref>` of an element the page removed prints `ok` and no text with exit 0, the same output as a hidden element, instead of `error: stale ref, run snapshot`. Real Chrome still resolves a removed node's backend id (DOM.resolveNode) until the node is garbage collected; SUBTREE_TEXT_JS then finds no box and returns ''. click and `wait --ref` check isConnected (STYLE_JS, Tab.ax_node, #349) and give the stale-ref error on the same refs. Severity (b) and (c): abx reports success for a read of an element that is gone, and the Done-when ('a node the page removed is a stale ref', INTENT.md; SKILL.md, DESIGN-abx.md and DECISIONS.md say the same) does not hold in a real browser. The unit test passes because its fake makes DOM.resolveNode fail for a removed node, which Chrome does only after GC. Number: 22 of 24 reads after removal (3 fresh loads x 2 regions x 2 refs x before/after a 5 s pause) printed ok with no text; the 2 stale-ref answers were run 3's dropped region after the pause, a node the page kept no reference to (collected). The region the page keeps in a variable gave ok and no text in 12 of 12 reads. — removed-summary.txt (from removed-br-x3.txt, removed.py, vt116.html; first sighting removed-br.txt)

Nits:
- **N1** `text` of a ref snapshot lists but that has no box of its own prints ok and no text: an `option` of a closed select (e64 'Large') and a ListMarker (e55 '1.'). Plain `text` shows the options' text. — edges-br.txt

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration: full stealth-check/t_abx.py on the fix"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the rf1 fix: cd abx && uv run pytest -q -n 12 (1403 passed, exit 0) | pass | `rf1-coder/unit.txt` |
| issue's proof, unit: the 9 text_of cases in abx/tests/test_stale_ref.py pass on the fix, the new case whose removed node still resolves among them; before the fix that case failed (red-unit.txt: 1 failed, 8 passed) | pass | `rf1-coder/green-unit.txt` |
| issue's proof, integration: t_abx.py --only check_text_ref,check_text_ref_removed on the fix, CDP 9342, web 8788 (3 PASS, 0 FAIL, exit 0); before the fix check_text_ref_removed failed with both reads at exit 0 'ok' and no text (red-integration-only.txt) | pass | `rf1-coder/integration-only.txt` |
| integration: full stealth-check/t_abx.py on the fix | not-exercised | this fix wave's brief says no full t_abx.py run: the verifier after this round runs it |
| tests untouched after the tests commit f2113117: no merge commits; the branch's own commits since then add 32 lines under abx/tests and stealth-check/t_abx.py and remove or change none | pass | `rf1-coder/tests-untouched.txt` |
| main-vs-branch regression: plain text and text --max 50 on 9 local pages, then wait --text and wait --gone on region.html, give the same output on main 53f51f9d and on the fix apart from screenshot paths (31 commands each, 0 lines differ) | pass | `rf1-coder/regress-diff.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks in that run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at c185fdcd: cd abx && uv run pytest -q -n 12 (1403 passed in 57.17s, exit 0) | pass | `r2-verifier/unit.txt` |
| tests untouched after the tests commit f2113117: no merge commits; git log -p --first-parent --no-merges f2113117..HEAD -- abx/tests stealth-check/t_abx.py adds 32 lines and removes or changes 0, so nothing needs a DECISIONS.md ruling | pass | `r2-verifier/tests-untouched.txt` |
| integration: full stealth-check/t_abx.py at c185fdcd, CDP 9335, web 8771 (SUMMARY: 313 PASS, 0 FAIL, 20 not exercised, 1637 INFO; exit 0); the three 'text <ref>: ... (#116)' checks PASS at lines 173-175, check_text_ref_removed among them; all 20 NOT-EXERCISED lines say screen locked | pass | `r2-verifier/integration.txt` |
| integration: focus and frontmost checks in that run | not-exercised | screen locked: screen-state.txt shows frontmost com.apple.loginwindow (loadavg.txt beside it: 8.07 8.25 8.18) |
| issue's proof end to end on local pages, own run (throwaway Chrome on 9340, server on 8785): region.html Results ref prints '2 tee times found' and '7:05 AM Front nine' only; its shadow StaticText ref prints that line alone; --max 10 cuts it with the truncation line; the hidden region prints no text, exit 0; after a reload the ref exits 1 'error: stale ref, run snapshot'; frames.html same-origin (f1e316) and cross-site (f2e3) button refs print their own text | pass | `r2-verifier/proof-br.txt` |
| issue's proof, 'a node the page removed is a stale ref' (r1 finding V1, which this fix wave addressed), own run of removed.py via ab and summarise.py (raw: removed-br-x3.txt): 3 fresh loads, 42 `text <ref>` reads; all 30 after a removal (vt116.html kept and dropped regions and a button in each, before and after a 5 s pause; region.html Results region and its shadow StaticText kept in a variable) exit 1 'error: stale ref, run snapshot' with no text, the 12 before removal print the rows; plain text and wait --text after the removal exit 0 | pass | `r2-verifier/removed-summary.txt` |
| main-vs-branch regression, same reproduction: plain text and text --max 50 on 9 local pages, then wait --text/--gone on region.html (31 commands each side, same Chrome, same served pages): outputs identical once the [br]/[main] tag and screenshot paths are masked (diff exit 0), 30 exit 0 and 1 exit 1 (the expected wait timeout) on each side; the removed-node reproduction on main 53f51f9d answers every `text <ref>` with exit 2 'unrecognized arguments' and gives the same clicks, plain text and wait as the branch (raw: regress-br.txt, regress-main.txt from regress.py; removed-main.txt) | pass | `r2-verifier/regress-diff.txt` |
| issue's proof, 'no new CDP method' (INTENT.md Out of scope): `text <ref>` of the removed Results region sends Target.getTargets, Target.attachToTarget, Page.createIsolatedWorld, Runtime.evaluate, DOM.resolveNode, Runtime.callFunctionOn and the error screenshot's Page.getLayoutMetrics and Page.captureScreenshot, all on the allowlist; the regression run's method multiset is identical on main and branch | pass | `r2-verifier/cdp-allowlist-check.txt` |

Nits:
- **N2** The `this !== document` clause guards production code for a unit-test stand-in: a real document's isConnected is true, and DECISIONS.md's rf1 entry says the clause exists because the wait unit tests run TEXT_JS in node on a stand-in document with no isConnected. Giving the stand-in isConnected (an added test line) would let the guard read `if (!this.isConnected) return null;`. — DECISIONS.md, rf1 entry 'Why `this !== document`'; regress-diff.txt shows plain text unchanged either way on real Chrome

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 72773bc1: cd abx && uv run pytest -q -n 12 (1403 passed, exit 0) | pass | `r1-review/unit.txt` |
| tests untouched after the tests commit f2113117: no merge commits, origin/main not ahead; the tests commit removes or changes 0 lines of main's tests; the branch's own commits since add 28 non-blank test lines and remove or change none, so no DECISIONS.md ruling is needed | pass | `r1-review/tests-untouched.txt` |
| issue's proof at the code under review: the raw r2-verifier full t_abx.py run at c185fdcd has the three 'text <ref>: ... (#116)' checks PASS (lines 173-175) and 'SUMMARY: 313 PASS, 0 FAIL, 20 not exercised' (line 1974); no code, test or doc file changed between c185fdcd and HEAD | pass | `r1-review/proof-lines.txt` |

Findings:
- **R1** (should-fix) REPORT.md still lists 'The full integration run on the rf1 fix' as not exercised and its Checks tables stop at rf1-coder, but the r2 verifier ran it at c185fdcd (313 PASS, 0 FAIL, all three #116 checks PASS) and passed the gate. The PR body's Verification likewise cites only the full run at 6e8517a2. A cold reader, and merge rule (4), read a report that understates what was proven on the code being merged. — proof-lines.txt (raw r2-verifier/integration.txt lines 173-175 and 1974); r2-verifier/verdict.json check 3

Nits:
- **R2** The docs say a load 'before or during' the read gives `stale ref, run snapshot`. A load that lands between DOM.resolveNode and Runtime.callFunctionOn would fail the second call, whose CDPError text ('Runtime.callFunctionOn: ...') on_ref's regex does not match, so abx would print `error: Runtime.callFunctionOn: ...`, exit 1, no text. No false success; only the message differs, and click shares the same on_ref path on main. — abx/abx/cli.py:554 matches only resolveNode|createIsolatedWorld|attachToTarget|getFullAXTree; abx/abx/page.py Tab.call sends Runtime.callFunctionOn with the objectId directly
- **R3** FakeChrome picks the text reader by the substring `"innerText" in fn`. A rewrite of SUBTREE_TEXT_JS that keeps its output but drops innerText would make the 9 text_of cases fall through to other branches and fail, pinning the tests to the reader's internals. `fn == page.SUBTREE_TEXT_JS` names the reader the command sends. — abx/tests/test_stale_ref.py:130; no other page.py function sent through Tab.call contains innerText today (only SETTLE_JS, SUBTREE_TEXT_JS, TEXT_JS do, and the latter two are the reader)

### rvf1-coder — coder round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["integration: full stealth-check/t_abx.py on this wave"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at d052b225 with this wave's changes, all under evidence/: cd abx && uv run pytest -q -n 12 (1403 passed, exit 0) | pass | `rvf1-coder/unit.txt` |
| tests untouched after the tests commit f2113117: no merge commits; the branch's own commits remove or change 0 lines under abx/tests and stealth-check/t_abx.py; this wave leaves no change outside evidence/ (0 lines of git status there) | pass | `rvf1-coder/tests-untouched.txt` |
| integration: full stealth-check/t_abx.py on this wave | not-exercised | this fix wave's brief says no full t_abx.py run: the verifier after it runs it. The wave changes only files under evidence/; r1-after.txt shows no file outside evidence/ differs from c185fdcd, which the r2 verifier's full run tested (313 PASS, 0 FAIL) |

### rvf1-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed in REPORT.md at 70c4ab30: the 'Not exercised' section has no line naming the full integration run on the rf1 fix (0 lines, 0 anywhere above ## Checks); it lists only the 20 locked-screen focus checks of each full run. The Checks tables equal report.py's output for every round before this one, and they now run through r2-verifier, r1-review and rvf1-coder | pass | `rvf1-verifier/r1-recheck.txt` |
| REPORT.md's new quotes of the r2 run match the raw file: its sha256 6755a16f... equals MANIFEST.tsv's row; line 1974 is 'SUMMARY: 313 PASS, 0 FAIL, 20 not exercised, 1637 INFO; exit 0'; lines 173-175 are the three '(#116)' text <ref> checks, all PASS; the quoted refs=['e380', 'e384'] outs=[(1, 'error: stale ref, run snapshot' occurs on line 175; 0 FAIL lines; all 20 NOT-EXERCISED lines say screen locked; removed-summary.txt says the 30 reads after a removal in 3 fresh loads all exit 1 stale ref | pass | `rvf1-verifier/r1-recheck.txt` |
| R1 fixed in the live PR #493 body (head 70c4ab30, not draft): its Verification cites the c185fdcd full run with 'SUMMARY: 313 PASS, 0 FAIL, 20 not exercised' and links REPORT.md; headings Why / What changed / Scope / Tradeoffs / Blast Radius / Verification in order; 40 lines, at the limit; identical to rvf1-coder/pr-body-after.md | pass | `rvf1-verifier/pr-body-check.txt` |
| unit suite at 70c4ab30: cd abx && uv run pytest -q -n 12 (1403 passed in 57.34s, exit 0) | pass | `rvf1-verifier/unit.txt` |
| tests untouched after the tests commit f2113117: no merge commits; git log -p --first-parent --no-merges f2113117..HEAD -- abx/tests stealth-check/t_abx.py has one commit (36d76ddd) adding 32 lines and removing or changing 0; no commit since c185fdcd touches tests | pass | `rvf1-verifier/tests-untouched.txt` |
| integration covers the code at HEAD: the fix wave changed only files under evidence/; no file outside evidence/ differs between c185fdcd and 70c4ab30, working tree included, and the abx, skills and stealth-check tree hashes are identical at both, so the r2 verifier's full t_abx.py run at c185fdcd (313 PASS, 0 FAIL, exit 0) ran this code. Per this round's brief no new integration run is needed for an evidence-only wave | pass | `rvf1-verifier/r1-recheck.txt` |
| integration: focus and frontmost checks | not-exercised | screen locked in the r2 verifier's run that covers this code: all 20 NOT-EXERCISED lines in r2-verifier/integration.txt say screen locked (r1-recheck.txt section 3); this round started no Chrome |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration: focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at e30d2b13: cd abx && uv run pytest -q -n 12 (1403 passed, exit 0) | pass | `r2-review/unit.txt` |
| tests untouched after the tests commit f2113117: no merge commits and origin/main not ahead; the tests commit removes or changes 0 of main's test lines; the branch's own commits since add 32 test lines and remove or change none (one commit, 36d76ddd), so no DECISIONS.md ruling is needed | pass | `r2-review/tests-untouched.txt` |
| issue's proof at the code under review: the raw r2-verifier full t_abx.py run at c185fdcd (sha256 equals MANIFEST.tsv) has the three 'text <ref>: ... (#116)' checks PASS (lines 173-175), 0 FAIL lines and 'SUMMARY: 313 PASS, 0 FAIL, 20 not exercised' (line 1974); no file outside evidence/ differs between c185fdcd and HEAD | pass | `r2-review/proof-lines.txt` |
| integration: focus and frontmost checks | not-exercised | screen locked: every NOT-EXERCISED line in the raw r2-verifier run says 'screen locked (frontmost=loginwindow)' (proof-lines.txt); this round's screen-state.txt is com.apple.loginwindow too |

### gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "issue-116-gatekeeper", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite after git merge origin/main ('Already up to date.': origin/main 53f51f9d is in HEAD a8a0b1fa): cd abx && uv run pytest -q -n 12, 1403 passed, exit 0 | pass | `gatekeeper/rebased-tests.txt` |
| tests untouched at HEAD a8a0b1fa: no merge commit on the branch; the tests commit f2113117 removes 0 lines of main's tests; the branch's own commits since add 32 test lines and remove or change 0, so no DECISIONS.md ruling is needed; test_allowlist.py unchanged against origin/main | pass | `gatekeeper/tests-diff.txt` |
| issue's proof and integration at c185fdcd (spot-checked raw file): SUMMARY 313 PASS, 0 FAIL, 20 not exercised, exit 0; the three '(#116)' text <ref> checks PASS at lines 173-175; the abx, skills and stealth-check trees at HEAD equal c185fdcd's, so the run covers the code being merged | pass | `gatekeeper/../r2-verifier/integration.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | ../r2-verifier/screen-state.txt: com.apple.loginwindow (screen locked) before the last full integration run; the diff touches neither abx/abx/chrome.py nor the restore_front flow in abx/abx/cli.py |
