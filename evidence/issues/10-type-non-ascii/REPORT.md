Closes #10

# #10 Type non-ASCII text (accents, emoji, CJK)

## What changed
`abx type` used to refuse anything outside printable ASCII (exit 2). It now types any printable character, including
Unicode space separators such as U+3000 and NBSP. Each character is still one trusted `Input.dispatchKeyEvent` keyDown
(carrying `text`) plus a keyUp. No new CDP method was added, and `Input.insertText` stays forbidden.

- `abx/abx/human.py` `key_for_char` (+13/-2):
  - An accented Latin letter uses its base letter's physical key: `é` is sent as `KeyE`/69, and `Ñ` as `KeyN` with Shift.
  - Every other character (東, 😀, €, ß, U+3000) is sent with `code ""` and keyCode 0, so it claims no physical key.
  - Tab, newline, control characters and invisible format characters (ZWJ, LRM/RLM, soft hyphen) are still a usage error (exit 2).
- Docs:
  - `skills/browser/SKILL.md`: the typing rule, including which characters are refused.
  - `README.md`: removed from "Not supported yet".
  - `TELLS.md` C15: the remaining gaps, which we accept: no composition events, the surrogate-pair keypress, and one keystroke per combining mark or VS16.
  - `DECISIONS.md`: the decision, plus the ruling on the replaced test.
- Tests (commit `593251e`, written before the code):
  - New unit tests in `abx/tests/test_human.py`.
  - `abx/tests/CONTRACT.md` updated.
  - New integration check in `stealth-check/t_abx.py`.
  - `probe.js` now logs beforeinput, input and composition events.
- After the tests commit, test files only gained `test_unicode_spaces_claim_no_key` (+8 lines). Nothing was edited, skipped or deleted.

## Proof
| check | result | evidence file |
|---|---|---|
| Spike: four ways to send é/東/😀, tried in a throwaway Chrome | pass | r1-coder/spike-variants.txt |
| New tests fail before the code | pass | r1-coder/red.txt |
| Unit suite: 131 passed (re-run by the reviewer, r2) | pass | r2-review/unit.txt |
| Integration `t_abx.py` (throwaway Chrome on port 9335): 42 PASS, including "type: non-ASCII lands; one trusted keydown per char; insertText, no composition". The value is `José Ñoño 東京` | pass | r2-verifier/integration.txt |
| Probe page `index.html`: `abx type e4 'José Ñoño 東京'` gives the exact value. Every beforeinput/input event is trusted `insertText`. There are 0 composition events, and webdriver and cdpEver are both false | pass | r2-verifier/e2e-summary.txt |
| Unicode spaces (U+3000, NBSP, thin space and others) land in an input, a textarea and a contenteditable | pass | r2-verifier/e2e-summary.txt |
| Refusals: ZWJ, LRM, soft hyphen, U+2028 and private-use characters exit 2 before Chrome is touched | pass | r2-verifier/e2e-transcript.txt |
| Typed non-ASCII text does not appear in the action log | pass | r2-verifier/e2e-transcript.txt |
| No CDP method added or removed | pass | r2-verifier/cdp-diff.txt |
| No test edited after the tests commit; one test only added | pass | r2-verifier/test-diff.txt, r2-review/diff-check.txt |
| Full code-point sweep: only accented Latin letters claim a physical key | pass | r1-review/edge-sweep.txt |
| All 14 accept/refuse claims in SKILL.md match the CLI | pass | rf1-verifier/claims.txt |
| Gate of every verdict | all pass or pass-with-fixes; should-fixes fixed | gates.txt |
| Unit suite on the rebased branch (origin/main 8491e01): 131 passed | pass | rebased-tests.txt |

## Unproven / not-exercised
- 3 integration focus checks were not exercised: the screen was locked (frontmost app was `com.apple.loginwindow`).
  `t_abx.py` prints them as FAIL "NOT EXERCISED". No focus code changed in #10 (r2-verifier/integration.txt).
- Integration was not re-run after the review fix wave. That wave changed only `skills/browser/SKILL.md`
  (rf1-verifier/no-code-change.txt).
- No real-site acceptance run, by the loop's rules. Behaviour was proven only on local pages.

## Deferred (nits, not fixed)
- R2: the `key_for_char` row in `abx/tests/CONTRACT.md` does not mention the accepted Zs spaces (r2-review/verdict.json).
- R4: the `DECISIONS.md` line "accepts any printable character" also leaves out the Zs spaces.
- R3: the C15 row in `TELLS.md` is out of order and long.
- V4: Chrome turns an NBSP in a contenteditable into a plain space. This is Chrome's doing, and a real keyboard gets the same result (r2-verifier/verdict.json).
- Follow-ups filed as new issues: IME composition (TELLS C15) and typing each grapheme cluster as one keystroke.

## Decisions made without you
- Accented letters use their base letter's physical key. Other characters claim no key (`code ""`, keyCode 0)
  instead of faking an IME key (`Process`/229). The spike showed that faking an IME key makes Chrome also fire a keypress, which a real IME never does.
- `Input.imeSetComposition` was not added. That would be a new CDP method and a stealth decision. The missing
  composition events are a known gap that we accept (TELLS C15).
- Unicode space separators (Zs) are accepted, typed as keys that claim no physical key (verifier finding V1).
- The old unit test `test_chars_outside_table_raise` was ruled wrong and replaced, because it encoded the old
  ASCII-only contract (recorded in DECISIONS.md).
- Merged by the burn-down gatekeeper under the burn-down merge rule.
