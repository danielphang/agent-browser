# #169 report: `press` sends Mac editing commands, and no text with Cmd/Ctrl/Option

**Goal.** `abx press` sends what Chrome on a Mac sends for a chord, so `Meta+ArrowUp` (the skill's own example) goes to
the top, `Meta+ArrowLeft` to the line start, and `Meta+Enter` shows the page no `keypress`.

**What changed.** `abx/abx/human.py` gained one table, `_MAC_COMMANDS`: Playwright's `macEditingCommands` rows for
Backspace, the arrows, Home, End, PageUp and PageDown, `insert*` dropped (55 rows, checked against patchright 1.64.4's
source by `r1-coder/table_check.py`). `press_key_events` puts the chord's commands on the main key's down, modifiers in
any order; Enter and Space carry `text` only with no modifier but Shift, otherwise the down is a `rawKeyDown`.
`clear_key_events` takes its `selectAll` from the table. Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`,
`TELLS.md` C19, `DECISIONS.md`. Tests first in 4e2a186 (additions only): `abx/tests/test_human.py`, a
`abx/tests/CONTRACT.md` paragraph, three `stealth-check/t_abx.py` checks on the new `stealth-check/www/keys.html`.

**Proof.** On the real CLI and a local page, in both integration runs: `scroll down 2000` then `press Meta+ArrowUp`
takes scrollY from 2000 to 0; after typing `hello world`, `press Meta+ArrowLeft` takes the caret from 11 to 0;
`press Meta+Enter` shows keydown/keyup with metaKey and no keypress (`r1-coder/integration.txt`). The same page in a
headless Chrome with main's `human.py` and then the branch's: the Meta and Control chords and the keypresses are the
only differences in that repro (`r1-coder/repro-compare.txt`). Its plain keys missed one change, found by the r1
verifier: in a focused field `Home` and `End` now scroll the page as on a Mac and move the caret only when nothing
scrolls, and `Shift+Home`/`Shift+End` select to the start/end of the whole text. `press End` in a textarea with the
caret at 3: main caret 3->10, branch caret 3 and scrollY 0->5324 (`r1-verifier/home-end-change.txt`,
`rf1-coder/homeend-compare.txt`). Plain ArrowLeft, ArrowUp, ArrowDown, Backspace, PageUp and PageDown behave as
before in the verifier's 80-row run (`r1-verifier/compare.txt`).

**Unproven / not exercised.** Focus checks (screen locked). On a real
Mac keyboard: Option+Space (types a no-break space there; abx sends no text, as the issue asks) and whether a key
released while Cmd is held shows a keyup. Integration FAILs outside this change: #34 (#149 signature) in run 1, #164
V1/RV1 (#209 signature) in run 2 (`r1-coder/flakes.txt`).

**Decisions made without you.** Control rows included, Escape and Tab rows left out, Option chords send no text,
Home/End keep their Mac rows (SKILL.md now points agents to the Meta chords for the caret in a field):
`DECISIONS.md` "`press` sends Mac editing commands…" (2026-12-06, #169).

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-169-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: commit 4e2a186 holds only tests (test_human.py, CONTRACT.md paragraph, t_abx.py checks, www/keys.html); 26 new unit tests red at it for the issue's reasons (KeyError 'commands'; text present with Alt/Control/Meta) | pass | `r1-coder/red-reasons.txt` |
| full unit suite at 03a5f67 (cd abx && uv run pytest -q): 589 passed | pass | `r1-coder/pytest.txt` |
| issue proof, unit: Meta+ArrowUp main down commands == ['moveToBeginningOfDocument'] (and 18 other rows, only that event carries commands); Meta/Control/Alt + Enter and Space send no text, main down rawKeyDown; Shift+Enter keeps '\r' | pass | `r1-coder/pytest.txt` |
| issue proof, local page via the real CLI (t_abx.py on www/keys.html, both runs): scroll down 2000 then press Meta+ArrowUp -> scrollY 2000 -> 0; type 'hello world' then press Meta+ArrowLeft -> caret (11,11) -> (0,0); press Meta+Enter -> keydown/keyup with metaKey, no keypress | pass | `r1-coder/integration.txt` |
| issue repro, main's human.py vs the branch's on the same page (headless Chrome 158): main Meta chords move nothing and Meta/Control/Alt+Enter/Space fire keypress; branch Meta+ArrowUp scrolls 2000->0, Meta+ArrowLeft caret 11->0, Meta+Backspace empties the line, no keypress; 13 specs identical incl. every plain key, 10 changed, all Meta/Control chords or keypress | pass | `r1-coder/repro-compare.txt` |
| table check: _MAC_COMMANDS equals Playwright's macEditingCommands rows for Backspace, arrows, Home, End, PageUp, PageDown (insert* dropped) plus Meta+KeyA: 55 rows, MATCH | pass | `r1-coder/table-check.txt` |
| tests-untouched diff: nothing under abx/tests or in stealth-check/t_abx.py changed after the tests commit 4e2a186; the tests commit adds lines only (0 removed or changed) | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at 03a5f67 (lane A, screen locked), two runs: 123 and 122 PASS; every other gating check passes in at least one run; the FAILs carry known flake signatures, #34 popup never requested (#149) in run 1, previous command's keyup in the key window (#209) for #164 V1/RV1 in run 2, in commands that send only type's char events | pass | `r1-coder/flakes.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt, screen-state-run2.txt: frontmost com.apple.loginwindow (screen locked) |
| main-vs-branch regression run | not-exercised | The verifier's check; the coder ran main's human.py only in the headless repro (repro-main.txt) |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-169-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch at 168ef68 (cd abx && uv run pytest -q): 589 passed | pass | `r1-verifier/pytest.txt` |
| issue proof, unit: Meta+ArrowUp main down commands == ['moveToBeginningOfDocument']; Meta/Control/Alt + Enter and Meta+Space send no text, main down rawKeyDown; Shift+Enter keeps '\r' (59 press/clear tests PASSED) | pass | `r1-verifier/pytest-press.txt` |
| issue proof, local pages, real CLI: after scroll down 2000, press Meta+ArrowUp -> scrollY 0; Meta+ArrowLeft in a textarea -> line start (single line 11->0 in t_abx; two-line textarea 22->11, not 0); press Meta+Enter -> keydown/keyup with metaKey, no keypress; t_abx.py has the three #169 checks and they PASS | pass | `r1-verifier/proof.txt` |
| integration t_abx.py at 168ef68 (lane A, screen locked): 123 PASS, 5 NOT-EXERCISED (focus, locked), 1 FAIL = #164 RV1 with the #209 signature (key list starts with the previous check's keyup on latefield2); the same FAIL line is in the #166 rf2 and #167 r1 runs made before this change, and type's events are byte-identical on main and the branch | pass | `r1-verifier/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines |
| tests-untouched diff: tests commit 4e2a186 adds lines only (0 removed/changed under abx/tests and t_abx.py); nothing under abx/tests or in t_abx.py changed after it; no merge commits. No DECISIONS.md ruling needed | pass | `r1-verifier/tests-diff.txt` |
| main-vs-branch regression run, real CLI, same commands, same local pages (keys.html + vkeys.html: page, preventDefault page, two-line textarea, input, contenteditable, type --clear; 80 rows each; 4 timed-out rows rerun clean): 45 same, 35 changed; every change is a Meta/Control/Alt chord now doing its macOS command, a keypress gone, or plain End/Shift+Home in a field (finding V1); preventDefault on keydown still cancels Meta+ArrowUp/Down and Meta+ArrowLeft/Backspace; type --clear unchanged | pass | `r1-verifier/compare.txt` |
| independent table check: press_key_events' main down vs Playwright's _commandsForCode and text rule for all 845 chords press accepts (every modifier subset and order x 13 keys): only the 8 Escape/Tab rows DECISIONS.md leaves out differ; clear_key_events selectAll matches Meta+KeyA | pass | `r1-verifier/table-check-v.txt` |

Findings:
- **V1** (should-fix) Plain End and Home in a focused text field no longer move the caret whenever the page can scroll: they scroll the page and leave the caret, and Shift+Home selects to the document start, not the line start. `press End` in a textarea with the caret at 3: main caret 3->10, branch caret stays 3 and the page jumps 0->5324; with the page scrolled, `press Home` in a textarea: main caret 22->11, branch caret stays 22. This is macOS/Playwright behaviour and the issue's design lists the Home/End rows, so it is not counted as Severity (a). But DECISIONS.md and REPORT.md say plain keys 'do what they did before (caret and scroll identical for ... Home, End ...)', and the coder's repro could not show otherwise: it only tested End with the caret already at the end, and only scrolled the page with nothing focused. SKILL.md lists Home/End and says nothing about this. An agent that presses End to reach the end of a field now gets ok, the caret does not move, and the field scrolls out of view. — home-end-change.txt (from regress-*.jsonl and homeend-*.jsonl); compare.txt rows 'textarea-caret-3 End', 'textarea-caret-end Shift+Home'

### rf1-coder — coder (fix wave rf1, after verify r1) round 2

gate: `{"gate": "pass", "stage": "issue-169-code", "round": 2, "role": "coder (fix wave rf1, after verify r1)", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) on the rf1 docs change: 589 passed | pass | `rf1-coder/pytest.txt` |
| integration t_abx.py at 7b9e964 (lane A, screen locked): 124 PASS, 0 FAIL, 5 not exercised (focus, locked), exit 0; the three #169 checks PASS (Meta+ArrowUp scrollY 2000 -> 0, Meta+ArrowLeft caret 11 -> 0, Meta+Enter no keypress) | pass | `rf1-coder/integration.txt` |
| issue proof on the local page via the real CLI (t_abx.py #169 checks at 7b9e964) | pass | `rf1-coder/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state-integration.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines |
| tests-untouched diff: no line under abx/tests or in stealth-check/t_abx.py changed after the tests commit 4e2a186; no merge commits; this wave changes DECISIONS.md, SKILL.md, REPORT.md and adds evidence only | pass | `rf1-coder/tests-diff.txt` |
