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
  (`check_ref`). A load before or during the read, or a node the page removed, gives `error: stale ref, run snapshot`
  and no text. `--max` cuts the element's text as it cuts the page's.
- No CDP method is added: `Tab.call` sends `Page.createIsolatedWorld`, `DOM.resolveNode` and
  `Runtime.callFunctionOn`, as `click` and `type` do.
- Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, and a `DECISIONS.md` entry for the choices below.

## Decisions made without you

Recorded in `DECISIONS.md`, entry "`text <ref>` prints the visible text of one element".

- A hidden element prints no text and exits 0. Chrome's `innerText` on an element that is not rendered returns its
  hidden text too.
- An iframe inside the element is not read. `SKILL.md` says so.
- The ref is checked once, after the read.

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

## Not exercised

- The 20 focus and frontmost checks of the integration run: the screen was locked (`r1-coder/screen-state.txt`,
  `com.apple.loginwindow`). Every NOT-EXERCISED line in `integration.txt` says `screen locked`.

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
