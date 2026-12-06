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
