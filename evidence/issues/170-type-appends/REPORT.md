# #170 report: `type` appends to what a field holds; `--clear` keys held 50-120 ms

**Goal.** `abx type <ref> "<text>"` without `--clear` adds the text at the end of what the field holds, wherever the
random click point put the caret; `--clear` still replaces, and its keys are held 50-120 ms like `press`'s (TELLS C6).
An empty field gets the same keys as before.

**What changed.** `abx/abx/page.py` gained `END_KEY_JS`, run on the ref after `FOCUS_JS`: for the focused field that
holds text it names the chord that puts the caret after it, `Meta+ArrowRight` (`moveToRightEndOfLine`) in a text,
search, url, tel, email, password or number input and in any `role=combobox` field, `Meta+ArrowDown`
(`moveToEndOfDocument`) in a textarea or contenteditable, and `''` for an empty field or a date/time input.
`cmd_type` sends it through `human.press_key_events` (#169's table) before the text. `Tab.keys` defaults to the
50-120 ms gap `press` passed by hand, so `--clear` and the new chord use it; `type_text` passes its old 15-45 ms Shift
gaps. Docs: `skills/browser/SKILL.md` (`type` appends, `--clear` replaces), `DESIGN-abx.md`, `TELLS.md` C6/C19,
`DECISIONS.md`. Tests first in c51947c (additions only): `abx/tests/test_type.py`, five `stealth-check/t_abx.py`
checks, five fields on `stealth-check/www/fields.html`. No new CDP method.

**Proof.** Real CLI, local page, t_abx.py at 8941d96 (`r1-coder/integration.txt:118-122`, 129 PASS, 0 FAIL): three
runs of `type <ref> " near me"` on the Search box holding `San Francisco golf courses` each read back
`San Francisco golf courses near me`; a textarea and a contenteditable append in 3 of 3; a number field 1234567 reads
back 12345670 in 3 of 3; an ARIA combobox whose ArrowDown picks a suggestion reads back `San Jose CA` in 3 of 3;
`hello` then ` world` into the empty box reads back `hello world`. Main on the same commands scrambles every
prefilled field in 3 of 3 runs, and SKILL.md's type / press Enter / type recipe in 3 of 3
(`r1-coder/repro-compare.txt`). `--clear`: unit test on a clock only abx's sleeps move shows every key 50-120 ms after
the last (red at c51947c: 19-44 ms, `r1-coder/red-reasons.txt`); page-measured KeyA/Backspace held 42.0/24.4 ms on
main, 82.3/94.3 ms on the branch. Unit suite 596 passed (`r1-coder/pytest.txt`).

**Decisions made without you** (`DECISIONS.md`, #170 entry).
- One-line fields and comboboxes get Cmd+ArrowRight, not the issue's Cmd+ArrowDown: on a page following the WAI-ARIA
  APG combobox pattern Cmd+ArrowDown replaced the value with a suggestion, and it steps a number input (57 -> 56);
  Cmd+ArrowRight did neither (`r1-coder/stepcheck.txt`). Real sites' comboboxes are unmeasured.
- Date/time inputs keep main's behaviour (an arrow changes their value); SKILL.md says to use `--clear` there.
- Contenteditable is included although the issue measured only an input; the same bug reproduced there on main.

**Unproven / not exercised.**
- Focus checks: not exercised, screen locked (`r1-coder/screen-state.txt`). The diff touches no launch or focus-restore code (`chrome.py`, `Run.act`).
- Real-site comboboxes (a search box with suggestions) with either chord: needs a real site.
- A textarea combobox with a multi-line value gets Cmd+ArrowRight, which ends only its current line.
- Main-vs-branch regression run beyond the issue's scenarios: the verifier's check.

**Superseded.** A first design (Cmd+ArrowDown everywhere) was measured and replaced before the first push:
`r1-coder/superseded-cmd-down/README.txt`.

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-170-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: commit c51947c holds only tests (test_type.py, five t_abx.py checks, five fields on www/fields.html; 155 lines added, 0 removed); 5 new unit tests red at it for the issue's reasons (no key between click and text; --clear keys 19-44 ms apart) | pass | `r1-coder/red-reasons.txt` |
| full unit suite at 8941d96 (cd abx && uv run pytest -q): 596 passed | pass | `r1-coder/pytest.txt` |
| issue proof, unit: a field holding text gets the page's chord (Meta+ArrowRight moveToRightEndOfLine / Meta+ArrowDown moveToEndOfDocument) after the click and before the text; an empty field gets only the text's keys; --clear sends no arrow; every key before the text 50-120 ms after the last on a clock only abx's sleeps move | pass | `r1-coder/pytest.txt` |
| issue proof, real CLI on www/fields.html (t_abx.py at 8941d96): three runs of ' near me' into the Search box holding 'San Francisco golf courses' each read back 'San Francisco golf courses near me'; textarea and contenteditable append in 3 of 3; number field 1234567 -> 12345670 in 3 of 3; ARIA combobox 'San Jose' -> 'San Jose CA' in 3 of 3; empty box 'hello' then ' world' -> 'hello world' | pass | `r1-coder/integration.txt` |
| issue repro, main (93da2a6) vs branch, same commands through the real CLI on a throwaway headless Chrome: main scrambles all five prefilled fields in 3 of 3 runs and SKILL.md's type / press Enter / type recipe in 3 of 3, --clear KeyA/Backspace held 42.0/24.4 ms; branch appends in every run, --clear held 82.3/94.3 ms (page-measured) | pass | `r1-coder/repro-compare.txt` |
| tests-untouched diff: nothing under abx/tests or in stealth-check/t_abx.py changed after the tests commit c51947c; the tests commit adds lines only | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at 8941d96 (lane A, screen locked): 129 PASS, 0 FAIL, 5 not exercised | pass | `r1-coder/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines |
| main-vs-branch regression run | not-exercised | The verifier's check; the coder ran main only on the issue's scenarios (repro-main.jsonl) |
