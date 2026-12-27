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

## Not exercised

- The 20 focus and frontmost checks of the integration run: the screen was locked (`r1-coder/screen-state.txt`,
  `com.apple.loginwindow`). Every NOT-EXERCISED line in `integration.txt` says `screen locked`.
- The full integration run on the rf1 fix: its brief left that run to the verifier after it. The three #116 checks
  ran alone (`rf1-coder/integration-only.txt`).

## Nits

- `text` of a ref that `snapshot` lists but that has no box of its own prints `ok` and no text: an `option` of a
  closed select and a ListMarker (verifier nit N1, `r1-verifier/edges-br.txt`).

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
