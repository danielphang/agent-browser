# #169 report: `press` sends Mac editing commands, and no text with Cmd/Ctrl/Option

**Goal.** `abx press` sends what Chrome on a Mac sends for a chord, so `Meta+ArrowUp` (the skill's own example) goes to
the top, `Meta+ArrowLeft` to the line start, and `Meta+Enter` shows the page no `keypress`.

**What changed.** `abx/abx/human.py` gained one table, `_MAC_COMMANDS`: Playwright's `macEditingCommands` rows for
Backspace, the arrows, Home, End, PageUp and PageDown, `insert*` dropped (55 rows, checked against patchright 1.64.4's
source by `r1-coder/table_check.py`, and independently over all 845 chords by `r1-verifier/table-check-v.txt`).
`press_key_events` puts the chord's commands on the main key's down, modifiers in any order; Enter and Space carry
`text` only with no modifier but Shift, otherwise the down is a `rawKeyDown`. `clear_key_events` takes its `selectAll`
from the table. Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`, `TELLS.md` C19, `DECISIONS.md`. Tests first in
4e2a186 (additions only): `abx/tests/test_human.py`, a `abx/tests/CONTRACT.md` paragraph, three
`stealth-check/t_abx.py` checks on the new `stealth-check/www/keys.html`. No new CDP method: `commands` is a parameter
of the allowlisted `Input.dispatchKeyEvent`.

**Proof.** On the real CLI and a local page, in every integration run: `scroll down 2000` then `press Meta+ArrowUp`
takes scrollY from 2000 to 0; after typing `hello world`, `press Meta+ArrowLeft` takes the caret from 11 to 0;
`press Meta+Enter` shows keydown/keyup with metaKey and no keypress (`r2-verifier/integration2.txt:115-117`, 124 PASS,
0 FAIL). Main on the same commands: scrollY stays 2000, the caret stays at 11, and Meta+Enter fires a keypress
(`r2-verifier/compare.txt`, first row). The 80-row main-vs-branch run over local pages gives 46 same and 34 changed,
every change intended: a Meta/Control/Alt chord now doing its macOS command, a keypress gone, or plain Home/End in a
focused field (below). Unit suite 589 passed, also after `git merge origin/main` (`gatekeeper/rebased-tests.txt`).
No test line changed after the tests commit (`gatekeeper/tests-diff.txt`).

The r1 verifier found one change the coder's docs had missed (V1, should-fix): in a focused field `Home` and `End`
now scroll the page as on a Mac and move the caret only when nothing scrolls, and `Shift+Home`/`Shift+End` select to
the start/end of the whole text. The rf1 wave kept the Mac rows and corrected `DECISIONS.md` and `SKILL.md` (agents
use the Meta chords for the caret in a field); the r2 verifier confirmed each new doc claim on both trees
(`r2-verifier/claims-compare.txt`).

**Unproven / not exercised.**
- Focus checks (launch front restore, no focus steal, restored after new-tab click): not exercised, screen locked in
  every run (`r2-verifier/screen-state-integration2.txt`). The diff does not touch `chrome.py` or `cli.py`
  (`gatekeeper/tests-diff.txt`).
- On a real Mac keyboard: Option+Space (types a no-break space there; abx sends no text, as the issue asks), Option+Enter,
  and whether a key released while Cmd is held shows a keyup. Needs the user: #224.
- Integration FAILs outside this change, in runs made beside other Chromes: #34 (#149 signature) and #164 V1/RV1 (#209
  signature) (`r1-coder/flakes.txt`, `r2-verifier/flakes.txt`). The final-code run alone has 0 FAIL.

**Deferred.** Nits R1 (one Backspace source in `clear_key_events`), R2 (tuple rows instead of space-joined strings),
V2 (two-line integration caret check) and C3 (Escape/Tab rows left out): follow-up #225. C2/V3 (Option chord
residuals): #224. No should-fix or blocking finding is open.

**Decisions made without you.** Control rows included, Escape and Tab rows left out, Option chords send no text,
Home/End keep their Mac rows (SKILL.md points agents to the Meta chords for the caret in a field):
`DECISIONS.md` "`press` sends Mac editing commands…" (2026-12-06, #169). The gatekeeper filed the nits as #225 rather
than holding the merge for them (the merge rule does not block on nits).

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

### r2-verifier — verifier (narrowed: the rf1 fix wave's finding V1, its diff, the main-vs-branch regression run) round 2

gate: `{"gate": "pass", "stage": "issue-169-verify", "round": 2, "role": "verifier (narrowed: the rf1 fix wave's finding V1, its diff, the main-vs-branch regression run)", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch at b136403 (cd abx && uv run pytest -q): 589 passed, exit 0 | pass | `r2-verifier/pytest.txt` |
| integration t_abx.py at b136403 (lane A, screen locked): run 2, alone, 124 PASS, 0 FAIL, 5 not exercised, exit 0, the three #169 checks PASS. Run 1, made while this verifier's two headless regression Chromes were busy, had 123 PASS and 1 FAIL = #164 RV1 with the open #209 signature, the same line r1 and the #166/#167 runs had before this change (integration.txt, flakes.txt) | pass | `r2-verifier/integration2.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state-integration.txt and screen-state-integration2.txt: frontmost com.apple.loginwindow (screen locked); integration2.txt NOT-EXERCISED lines |
| tests-untouched diff: no merge commits; no line under abx/tests or in stealth-check/t_abx.py changed after the tests commit 4e2a186, which adds lines only (0 removed). No DECISIONS.md ruling needed | pass | `r2-verifier/tests-diff.txt` |
| issue proof, real CLI, local pages: after scroll down 2000, press Meta+ArrowUp -> scrollY 0; Meta+ArrowLeft in a textarea -> line start (11->0 one line in t_abx; 22->11 in a two-line textarea); Meta+Enter -> keydown/keyup with metaKey, no keypress. Main on the same commands: scrollY stays 2000, caret stays, a keypress | pass | `r2-verifier/proof.txt` |
| main-vs-branch regression run, real CLI, same commands, same local pages (r1's cli_regress.py, main b095b8b vs branch b136403, 80 rows each, 0 timeouts): 46 same, 34 changed, the same changed set r1 classified as intended (r1's 35th, page Shift+Space, was a timeout there and is the same on both trees here); both trees reproduce r1's rows exactly, 80/80 (r1-vs-r2.txt). Plus the rf1 doc claims run on both trees (claims-compare.txt); r1 rows vs these: r1-vs-r2.txt | pass | `r2-verifier/compare.txt` |

### r1-review — code reviewer (correctness, readability, docs, CDP allowlist, evidence; lenses: minimize reader load, test behavior not implementation) round 1

gate: `{"gate": "pass", "stage": "issue-169-review", "round": 1, "role": "code reviewer (correctness, readability, docs, CDP allowlist, evidence; lenses: minimize reader load, test behavior not implementation)", "failed_checks": [], "not_exercised": ["integration run (t_abx.py) and main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on the branch at a299e90 (cd abx && uv run pytest -q): 589 passed, exit 0 | pass | `r1-review/pytest.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges 4e2a186..HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits, the tests commit 4e2a186 adds lines only (4/0, 48/0, 37/0). No DECISIONS.md ruling needed | pass | `r1-review/tests-diff.txt` |
| integration run (t_abx.py) and main-vs-branch regression run | not-exercised | Reviewer role reads the diff; not re-run. Both ran at the same code (no abx/stealth-check change since 03a5f67): r2-verifier/integration2.txt 124 PASS 0 FAIL, r2-verifier/compare.txt 80 rows, raw lines spot-checked in rf1-coder/integration.txt:115-117 |

### gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "issue-169-gatekeeper", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite after git merge origin/main (already up to date; origin/main b095b8b is the branch's base), macOS, cd abx && uv run pytest -q: 589 passed | pass | `gatekeeper/rebased-tests.txt` |
| tests-untouched diff at the final head 0e46f71: no merge commits; nothing under abx/tests or in stealth-check/t_abx.py changed after the tests commit 4e2a186, which adds lines only. No unruled test change | pass | `gatekeeper/tests-diff.txt` |
| gate.py on every verdict: no failed check and no blocking finding in any round; last verifier (r2) pass, last reviewer (r1-review) pass | pass | `gatekeeper/gates.txt` |
| spot-check: raw files cited by the last verifier and reviewer say what their verdicts claim | pass | `gatekeeper/spot-check.txt` |
