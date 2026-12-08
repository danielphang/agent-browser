# #279 `abx type` types emoji and symbols newer than Python's Unicode tables

## What changed
- `abx/abx/human.py` `key_for_char` refuses a character by Unicode category: Cc, Cf, Cs, Co, Zl, Zp (control,
  format, surrogate, private use, line and paragraph separators). It used `str.isprintable()`, which calls every
  code point the running Python does not know (category Cn) unprintable. So CPython 3.13 (Unicode 15.1) refused
  U+1FAE9 🫩 and the riyal sign U+20C1, and 3.11 (Unicode 14.0) also refused 2022 emoji such as U+1FA77
  (`r1-coder/repro-main.txt`, `r1-coder/categories.txt`). Cn now types as a character with no US key
  (`code ""`, keyCode 0), the path 😀 already takes. No new CDP method, no new event shape.
- `DESIGN-abx.md` (type) lists what is refused; `DECISIONS.md` records the rule and its tradeoff.
  `skills/browser/SKILL.md` already promises single emoji, which now holds for recent ones.
- Tests first in commit 0ab79a67, added lines only: `abx/tests/test_human.py` gains
  `test_char_newer_than_python_unicode_claims_no_key` (U+1FAE9, U+1FADF, U+1FAEA, U+20C1),
  `test_separators_surrogates_and_private_use_raise` (U+2028, U+2029, a lone surrogate, U+E000) and
  `test_cli_accepts_emoji_newer_than_python`; `stealth-check/t_abx.py` gains check 186.

## Proof it works
- Issue's Done-when, integration (`r1-coder/integration.txt` line 20, `r1-coder/integration/transcript.txt`
  lines 72-78): `abx type e4 'so tired 🫩 ⃁' --clear` exits 0 with `ok`, the Name field holds
  `so tired 🫩 ⃁`, the keydowns for U+1FAE9 and U+20C1 carry `code ""` and keyCode 0, and all 12 input events
  are trusted `insertText`. The full run is 186 PASS, 0 FAIL, 5 not exercised (focus only).
- Unit: the new cases fail on main's code (`r1-coder/red.txt`, 5 failed) and pass on the branch with the full suite
  (`r1-coder/unit.txt`, 708 passed). `test_human.py` also passes on CPython 3.11 and 3.14
  (`r1-coder/other-pythons.txt`).
- Blast radius, measured over all 1,114,112 code points on CPython 3.11, 3.13 and 3.14: only category Cn changes,
  and only from refuse to accept (`r1-coder/predicate-diff.txt`, `r1-coder/other-pythons.txt`).
- No test line removed or changed after the tests commit, no merge commits (`r1-coder/tests-untouched.txt`).

## Decisions made without you
- Cn also holds the 66 noncharacters and code points unassigned in every Unicode version; Python cannot tell them
  from characters newer than its tables, so abx now types them as asked instead of refusing. Rejected: a
  `unicodedata2` dependency, and a noncharacter guard (`DECISIONS.md`, #279 entry).

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state.txt`, `com.apple.loginwindow`). The diff touches no
  launch or focus code.
- Main-vs-branch full integration run: left to the verifier.
- Chrome's handling of a noncharacter or never-assigned code point was not run.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)", "main-vs-branch regression run (full t_abx.py on main)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 0ab79a67 with main's human.py; the 4 Cn cases (U+1FAE9, U+1FADF, U+1FAEA, U+20C1) raise ValueError 'not a single printable character' and the CLI parse of "so tired 🫩" exits 2; 5 failed, 703 passed | pass | `r1-coder/red.txt` |
| unit suite on the branch at fde494e8 (708 passed) | pass | `r1-coder/unit.txt` |
| issue proof (unit): U+1FAE9, U+1FADF, U+1FAEA and U+20C1 give the no-key keyDown(text)/keyUp pair (code "", keyCode 0); U+2028, U+2029, a lone surrogate and U+E000 still raise, as tab, newline, NUL and ZWJ do in the unchanged test_unprintable_chars_raise; `abx type e30 "so tired 🫩"` parses | pass | `r1-coder/unit.txt` |
| issue proof (integration, t_abx.py check 186): `abx type e4 'so tired 🫩 ⃁' --clear` exits 0 with `ok`; index.html's Name field holds 'so tired \U0001fae9 \u20c1'; keydowns for U+1FAE9 and U+20C1 carry code '' and keyCode 0; all 12 input events are trusted insertText (integration.txt line 20; integration/transcript.txt lines 72-78 and the later snapshot at line 243) | pass | `r1-coder/integration.txt` |
| integration t_abx.py at fde494e8 (lane A, screen locked): 186 PASS, 0 FAIL, 5 not exercised (focus only), exit 0; every probe-wide tell check passes | pass | `r1-coder/integration.txt` |
| tests-untouched: git diff 0ab79a67 -- abx/tests stealth-check/t_abx.py is empty at fde494e8; the tests commit adds lines only (22 + 16, 0 removed); no merge commits | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch regression run (full t_abx.py on main) | not-exercised | left to the verifier. The coder ran the full integration on the branch only; repro-main.txt shows main refusing the same text at argument parsing (exit 2). |
