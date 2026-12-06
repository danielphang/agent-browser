# #170 report: `type` appends to what a field holds; `--clear` keys held 50-120 ms

**Goal.** `abx type <ref> "<text>"` without `--clear` adds the text at the end of what the field holds, wherever the
random click point put the caret; `--clear` still replaces, and its keys are held 50-120 ms like `press`'s (TELLS C6).
An empty field gets the same keys as before.

**What changed.** `abx/abx/page.py` gained `END_KEY_JS`, run on the ref after `FOCUS_JS`: for the focused field that
holds text it names the chord that puts the caret after it, `Meta+ArrowRight` (`moveToRightEndOfLine`) in a text,
search, url, tel, email, password or number input and in any `role=combobox` field (`Meta+ArrowLeft`,
`moveToLeftEndOfLine`, when its computed CSS `direction` is `rtl`: fix wave rf1, verifier V1), `Meta+ArrowDown`
(`moveToEndOfDocument`) in a textarea or contenteditable, and `''` for an empty field or a date/time input.
`cmd_type` sends it through `human.press_key_events` (#169's table) before the text. `Tab.keys` defaults to the
50-120 ms gap `press` passed by hand, so `--clear` and the new chord use it; `type_text` passes its old 15-45 ms Shift
gaps. Docs: `skills/browser/SKILL.md` (`type` appends, `--clear` replaces), `DESIGN-abx.md`, `TELLS.md` C6/C19,
`DECISIONS.md`. Tests first in c51947c (additions only): `abx/tests/test_type.py`, five `stealth-check/t_abx.py`
checks, five fields on `stealth-check/www/fields.html`; for rf1 in da9036c (additions only): one t_abx.py check and
two right-to-left fields. No new CDP method.

**Proof.** Real CLI, local page, t_abx.py at 8941d96 (`r1-coder/integration.txt:118-122`, 129 PASS, 0 FAIL): three
runs of `type <ref> " near me"` on the Search box holding `San Francisco golf courses` each read back
`San Francisco golf courses near me`; a textarea and a contenteditable append in 3 of 3; a number field 1234567 reads
back 12345670 in 3 of 3; an ARIA combobox whose ArrowDown picks a suggestion reads back `San Jose CA` in 3 of 3;
`hello` then ` world` into the empty box reads back `hello world`. Main on the same commands scrambles every
prefilled field in 3 of 3 runs, and SKILL.md's type / press Enter / type recipe in 3 of 3
(`r1-coder/repro-compare.txt`). `--clear`: unit test on a clock only abx's sleeps move shows every key 50-120 ms after
the last (red at c51947c: 19-44 ms, `r1-coder/red-reasons.txt`); page-measured KeyA/Backspace held 42.0/24.4 ms on
main, 82.3/94.3 ms on the branch. Unit suite 596 passed (`r1-coder/pytest.txt`).

**Proof, right-to-left (rf1).** At 3595a99 `type` put the text at the start of every one-line field whose computed
direction is rtl, 0/3 each (`rf1-coder/repro-before.txt`; Cmd+ArrowRight moves to the visual right end). At 69fb1c9,
` abc` lands at the logical end in 3/3 runs in all 11 fields of `rf1-coder/www/dir.html` (dir attribute, inherited
dir, CSS-only direction, dir=auto with Hebrew, Latin, digits or mixed text, LTR with Hebrew, plaintext, rtl
combobox, rtl textarea; `rf1-coder/repro-after.txt`); main is 0/3 in all 11 (`rf1-coder/repro-main.txt`). t_abx.py at
69fb1c9: 130 PASS, 0 FAIL, the new check reads back `שלום עולם טוב מאוד ok` and `תל אביב יפו מרכז ok` in 3/3
(`rf1-coder/integration.txt`). Unit suite 596 passed (`rf1-coder/pytest.txt`).

**Proof, final code (r2 verifier and r1 reviewer, independent).** The r2 verifier re-ran everything at 0c22055, the
last code commit: unit 596 passed (`r2-verifier/pytest.txt`); t_abx.py 130 PASS, 0 FAIL, 5 focus checks not exercised
(`r2-verifier/integration.txt`); the Done-when on its own driver and page, `San Francisco golf courses` + ` near me`
3/3, textarea 3/3, empty field unchanged, `--clear` KeyA/Backspace held 68.0-112.1 ms page-measured against main's
18.1-31.3 ms (`r2-verifier/analysis.txt`); 11 rtl fields on its own page, branch 33/33, main 0/33
(`r2-verifier/rtl-branch.txt`, `rtl-main.txt`); main-vs-branch on 15 edge fields, 0 regressions. The r1 reviewer
read the whole diff at 8f3371d (the code is byte-identical at the merged head) and found 4 nits, nothing blocking or
should-fix (`r1-review/verdict.json`). After `git merge origin/main` (already up to date; main is 93da2a6) the unit
suite is 596 passed on macOS (`rebased-tests.txt`).

**Gatekeeper.** Every verdict gates pass or pass-with-fixes (`gates.txt`; r1-verifier's one should-fix, V1 rtl, was
fixed by rf1 and re-checked by r2). Spot checks: `r2-verifier/rtl-branch.txt` ends in 3/3 for all 11 fields, exit 0;
`r2-verifier/integration.txt:381` reads `130 PASS, 0 FAIL, 5 not exercised`; `r1-review/code-lines.txt` matches
`page.py:185-198` at the head. Test-change rule: no merge commits after c51947c, and the branch removes or changes 0
lines under `abx/tests` or in `stealth-check/t_abx.py` (in c51947c, after it, and against main), so nothing needs a
ruling.

**Decisions made without you** (`DECISIONS.md`, #170 entry).
- One-line fields and comboboxes get Cmd+ArrowRight, not the issue's Cmd+ArrowDown: on a page following the WAI-ARIA
  APG combobox pattern Cmd+ArrowDown replaced the value with a suggestion, and it steps a number input (57 -> 56);
  Cmd+ArrowRight did neither (`r1-coder/stepcheck.txt`). Real sites' comboboxes are unmeasured (#227).
- Date/time inputs keep main's behaviour (an arrow changes their value); SKILL.md says to use `--clear` there.
- Contenteditable is included although the issue measured only an input; the same bug reproduced there on main.
- Right-to-left is decided by computed CSS `direction`, not the verifier's suggested `:dir(rtl)`: computed direction
  matched where the caret went in all 11 measured fields; `:dir(rtl)` misses CSS-only `direction:rtl`
  (`rf1-coder/repro-before.txt` BEFORE rows).
- Merged with the review nits open (gatekeeper): the loop cap was not reached and no should-fix was open, so the merge
  rule held; the nits went to #231 instead of another fix wave.

**Unproven / not exercised.**
- Focus checks (launch front restore, no focus steal, front restored after a new-tab click): not exercised in any
  round, screen locked (`r2-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or
  focus-restore code (`chrome.py`, `Run.act`, `restore_front`).
- Real-site comboboxes (a search box with suggestions) with either chord, and a textarea combobox holding several
  lines, which Cmd+ArrowRight ends only on the current line: #227, needs a real site.
- Right-to-left measured with Hebrew in headless Chrome only; Arabic text and real rtl sites are unmeasured.

**Deferred.**
- #231, follow-up to #170: R1 precedence in END_KEY_JS, R2 SKILL.md wrap, R3 `abx type --help` text, R4 text always
  lands after a signature (not reproduced), V2 a select-on-focus field now gets the text appended.
- Found along the way, not caused by this PR: #228 a contenteditable ending in a `contenteditable=false` chip can drop
  the typed text and still print ok (main too); #229 the first key lands 1-7 ms after the click's mouseup; #230
  SKILL.md's Meta+ArrowLeft/Right line is reversed in rtl fields (from #169).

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-170-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, front restored after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 69d9877 (cd abx && uv run pytest -q): 596 passed | pass | `r1-verifier/pytest.txt` |
| integration t_abx.py at 69d9877 (lane A, screen locked): 129 PASS, 0 FAIL, 5 not exercised (all lock-forced focus checks); the five #170 checks pass, incl. the Done-when's `type` twice into one field on fields.html | pass | `r1-verifier/integration.txt` |
| focus checks (launch front restore, no focus steal, front restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines |
| tests-untouched diff: git diff c51947c HEAD -- abx/tests stealth-check/t_abx.py stealth-check/www is empty; c51947c (parent origin/main 93da2a6) adds 155 lines, removes 0; no merge commits; nothing to rule in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof, verifier's own driver through the real CLI on a local page (www/edges.html, throwaway headless Chrome): `type <ref> " near me"` on an input holding `San Francisco golf courses` reads back `San Francisco golf courses near me` 3/3; textarea appends 3/3; empty field `hello` then ` world` = `hello world` with no key before the text (same as main); --clear KeyA/Backspace held 71.1-120.0 ms page-measured on the branch (main 24.0-47.2 ms), plus the unit fake-clock test in pytest.txt | pass | `r1-verifier/analysis.txt` |
| main (93da2a6, git archive) vs branch (69d9877) regression run, same verify.py, 3 runs each, 15 fields: branch reads back the expected value at least as often as main on every field (0 regressions); main 0/3 on every prefilled field but one (rich 1/3) | pass | `r1-verifier/analysis.txt` |

Findings:
- **V1** (should-fix) In a right-to-left input (dir=rtl, a Hebrew or Arabic site) Meta+ArrowRight (moveToRightEndOfLine) is visual and puts the caret at the logical START, so `type` prepends: 'שלום עולם טוב מאוד' + ' abc' reads back ' abcשלום עולם טוב מאוד' in 3/3 runs, exit 0, while SKILL.md now says the text goes at the end. Not a regression: main put it mid-text in 3/3. Same mechanism for an rtl combobox. — analysis.txt (rtl rows, branch); rtl-probe.txt: click + press Meta+ArrowRight -> selectionStart 0 of 18 (3/3), Meta+ArrowLeft -> 18 of 18 (3/3)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-170-code (fix wave rf1)", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, front restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) on da9036c + the rf1 fix, the tree committed as 69fb1c9: 596 passed | pass | `rf1-coder/pytest.txt` |
| integration t_abx.py at 69fb1c9 (lane A, screen locked): 130 PASS, 0 FAIL, 5 not exercised (all lock-forced focus checks); the five r1 #170 checks still pass | pass | `rf1-coder/integration.txt` |
| V1 proof, real CLI (t_abx.py at 69fb1c9): three runs of ' ok' into the dir=rtl 'Hebrew name' and the CSS-only direction:rtl 'Hebrew city' on www/fields.html each read back the text followed by ' ok' | pass | `rf1-coder/integration.txt` |
| V1 proof, real CLI on rf1-coder/www/dir.html at 69fb1c9's abx: ' abc' appended at the logical end in 3/3 runs in all 11 fields (dir=rtl, CSS direction:rtl, inherited dir=rtl, dir=auto Hebrew/Latin/digits/mixed, LTR with Hebrew, unicode-bidi:plaintext, rtl combobox, rtl textarea); before the fix every field with computed direction rtl was 0/3 (repro-before.txt) | pass | `rf1-coder/repro-after.txt` |
| main-vs-branch regression run, same dirprobe.py on dir.html: main 93da2a6 (git archive) 0/3 in all 11 fields, branch 3/3 in all 11; t_abx.py's other #170 checks pass at 69fb1c9 | pass | `rf1-coder/repro-main.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges c51947c..HEAD -- abx/tests stealth-check/t_abx.py stealth-check/www shows only da9036c, 0 removed or changed lines, no merge commits; nothing to rule | pass | `rf1-coder/tests-diff.txt` |
| focus checks (launch front restore, no focus steal, front restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines. The diff touches no launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-170-verify (after fix wave rf1)", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, front restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 0c22055 (cd abx && uv run pytest -q): 596 passed, exit 0 | pass | `r2-verifier/pytest.txt` |
| integration t_abx.py at 0c22055 (lane A, screen locked): 130 PASS, 0 FAIL, 5 not exercised (all lock-forced focus checks), exit 0; all six #170 checks pass, incl. the new rtl check (dir=rtl and CSS direction:rtl inputs, 3/3 each append ' ok') and the Done-when's `type` twice into one field on fields.html | pass | `r2-verifier/integration.txt` |
| focus checks (launch front restore, no focus steal, front restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines. The fix wave touches no launch or focus code. |
| tests-untouched diff: no merge commits in c51947c..HEAD; git log -p --first-parent --no-merges c51947c..HEAD -- abx/tests stealth-check/t_abx.py stealth-check/www shows only da9036c, 17 added lines, 0 removed or changed; nothing to rule in DECISIONS.md | pass | `r2-verifier/tests-diff.txt` |
| V1 proof on the verifier's own page (www/rtl2.html, rtlprobe.py, real CLI, throwaway headless Chrome 9351): rtl text ending in Latin, rtl search/email/url/tel/number inputs, rtl input in an open shadow root, rtl contenteditable role=combobox (the non-input combobox path the fix newly reaches), rtl contenteditable textbox, ltr-forced input on an rtl page, LTR control: branch 3/3 in all 11 fields (33/33), exit 0 every type; rtl number field read back 12345670, not stepped | pass | `r2-verifier/rtl-branch.txt` |
| issue proof (Done-when) on the verifier's driver (verify.py, www/edges.html, real CLI): input `San Francisco golf courses` + ' near me' 3/3; textarea append 3/3; empty field `hello` then ` world` = `hello world` 3/3 with no key before the text; --clear KeyA/Backspace held 68.0-112.1 ms page-measured (main 18.1-31.3 ms); rtl field now gets Meta+ArrowLeft, ArrowLeft held 58.1-116.0 ms, appends 3/3 | pass | `r2-verifier/analysis.txt` |
| main (93da2a6, git archive) vs branch (0c22055) regression runs, same commands: rtl2.html main 0/33 vs branch 33/33; edges.html 15 fields x 3 runs, branch reads back the expected value at least as often as main on every field (regressions: 0) | pass | `r2-verifier/analysis.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-170-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 8f3371d (cd abx && uv run pytest -q): 596 passed, exit 0 | pass | `r1-review/pytest.txt` |
| tests-untouched diff: no merge commits in c51947c..HEAD; only da9036c touches abx/tests or t_abx.py after the tests commit, 0 removed or changed lines; c51947c itself removes 0; nothing to rule in DECISIONS.md | pass | `r1-review/tests-diff.txt` |
