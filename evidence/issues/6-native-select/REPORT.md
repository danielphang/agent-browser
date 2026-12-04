Closes #6

# #6 Native `<select>`: `abx select` — report (gatekeeper, after round 3)

**Outcome: left open as a draft.** The round-3 verifier gate is `fail`: two `should-fix` defects it reproduced are still open (V7, V8). The loop cap of 3 rounds is used up. No reviewer ran. No `blocking` finding was raised in any round, so the PR is not abandoned. Gates for every verdict: `evidence/issues/6-native-select/gates.txt`.

## Intent
Agents can choose an option in a native `<select>` with `abx select <eN> "<option>"`. Only trusted input is used: a click and real key events. No script sets the value. Out of scope: list boxes / `multiple` (refused), real sites, and the agent Chrome on port 9222. Tier: high, because it changes input/stealth behaviour, although it adds no new CDP method. Full text: `INTENT.md`.

## What changed
- `abx select <ref> "<option>"` (`abx/abx/cli.py`, `abx/abx/page.py`) works in these steps:
  1. Read the options in the isolated world.
  2. Match the option label exactly. If no label matches exactly, match ignoring case.
  3. Click the select. On macOS this also opens the native menu.
  4. Type the label key by key until type-ahead selects the option.
  5. Click again if the AX tree still says the menu is `expanded`.
- r2: Chrome type-ahead cycles on a repeated or single character, so typing `11` stops at `10`. When typing the label does not reach the option, abx waits for type-ahead to reset (1.2–1.6 s) and presses the first character again, at most once per option that starts with that character.
- r3: These are refused before any input:
  - options that match `:disabled`, which includes options inside `<optgroup disabled>`
  - options with the `hidden` attribute (a honeypot risk)
  - unknown options, disabled selects, non-selects, list boxes and stale refs

  If a `CDPError` happens while typing, abx reports `the page changed while selecting (now <url>)`.
- `type_text(text, until=None)` can stop early. `click_ref`'s error mapping became `on_ref`.
- Test page `stealth-check/www/select.html`. The probe now records `input`/`change` events and select values. `t_abx.py` has 3 new `select:` checks. Unit tests are in `abx/tests/test_select.py`.
- Docs updated: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, `TELLS.md` (C15/C16), `DECISIONS.md`.

## Proof (paths relative to `evidence/issues/6-native-select/`)
| check | result | evidence file |
|---|---|---|
| Spike: a click opens the menu; CDP Escape/Arrow/Enter do not move or close it; a typed letter selects (trusted input+change); a second click closes it | pass | r1-coder/spike.txt |
| Red run before the implementation | 13 failed | r1-coder/red.txt |
| Unit suite at dfcc8db (re-run by the verifier) | 142 passed | r3-verifier/pytest.txt |
| Integration t_abx.py: 44 PASS, including the 3 `select:` checks (trusted keys on the select, trusted input+change, progFocus 0, multi-word type-ahead, unknown option refused with no change) | pass | r3-verifier/integration.txt |
| No new CDP method; no forbidden call in the added lines; allowlist test passes | pass | r3-verifier/allowlist.txt |
| V1 (r1): repeated-character options (`11`, `22`) and a lone `2` after `10` are now reached | pass | r2-verifier/verify.txt, r3-verifier/verify.txt |
| V3 (r2): option in `<optgroup disabled>` refused before any input | pass | r3-verifier/verify.txt |
| V6 (r2): option with the `hidden` attribute refused before any input | pass | r3-verifier/verify.txt |
| V4 (r2): jump menu where an option passed on the way navigates: clean `page changed` error, no raw CDPError | pass | r3-verifier/verify.txt |
| Regression on edge2 (Venus, Coconut, Day 11, Zug): exit 0, all events trusted, `webdriver` False, progFocus 0 | pass | r3-verifier/verify.txt |
| Placeholder `<option disabled selected hidden>`: other options can be chosen; the placeholder itself is refused | pass | r3-verifier/verify.txt |
| **V7**: a change handler that replaces the select in place (no navigation) is not detected. 14 stray trusted keys go to `<body>`, then a misleading `could not select` error (3/3) | **fail** | r3-verifier/jump-repeat.txt |
| **V8**: jump menu where the *wanted* option navigates (Go → Canada). The option is chosen (probe go=`ca`), but abx exits 1 with `page changed` (4/4) | **fail** | r3-verifier/jump-repeat.txt |
| Tests changed since the tests commit 3850532: only test_select.py, +90/−2; nothing removed or skipped | see "Unruled" | r3-verifier/tests-diff.txt |

## Unproven / not exercised
- Integration focus/front-app checks (3). The screen was locked (frontmost = `com.apple.loginwindow`), so they were not exercised: r3-verifier/integration.txt.
- The real macOS NSMenu (screen unlocked) was never seen. Still unproven: whether the menu appears over another app, whether type-ahead reaches the open menu, and whether the second click closes it. Screen-lock evidence: r1-coder/integration-not-run.txt, r3-verifier/verify.txt.
- No real-site acceptance run (none is allowed in this loop).

## Deferred should-fix (open; this is why the PR is left open)
- **V7** (`cli.py` cmd_select / `page.py` SELECTED_JS): detect a detached select (`!this.isConnected`) and stop before the next key. Evidence: r3-verifier/jump-repeat.txt, edge3.html.
- **V8** (`cli.py` cmd_select): when the navigation came after the key that lands on the wanted option, report success (`selected:` plus the new url). At minimum, say in the error and in SKILL.md that the option may have been chosen. Evidence: r3-verifier/jump-repeat.txt.

Nits, not fixed:
- V9: an option hidden only by CSS `display:none` can still be selected.
- V10: inside `<fieldset disabled>`, the error message is `option ... disabled or hidden` instead of `cannot select (disabled)`.
- V11: one unit test asserts a substring of the JS source instead of behaviour.
- V2 / R3-2: a trusted `change` fires for each option passed on the way, including the placeholder or a hidden option (TELLS C16).

## Unruled
- **Test change V5 needs a ruling.** The r2 coder relaxed `test_select_unreachable_by_typing_fails_and_closes_menu` from `typed == "Z"` to `set(typed) == {"Z"} and len(typed) <= 3`. The reason given in DECISIONS.md is that the test's fake type-ahead never cycles, but real Chrome's does. DECISIONS.md marks this as pending the orchestrator's ruling, and nobody has ruled yet. A merge would need that ruling first.

## Decisions made without you
- Click + type-ahead + click was chosen over keyboard-only focus (Tab), because Tab has no reliable starting point (DECISIONS.md).
- No new CDP method was added. `Accessibility.getFullAXTree`, which is already allowlisted, reads `expanded`.
- Options with `:disabled` or `hidden` are refused, treating hidden options as a honeypot risk (DECISIONS.md r3).
- Fallback for type-ahead cycling: wait more than 1 s, then press the first character again (DECISIONS.md r2).
- Gatekeeper: the PR is left open instead of abandoned, because only `should-fix` findings survived the loop cap, not `blocking` ones.
- Gatekeeper: two follow-up issues were filed: one for the visible-menu proof (needs-user) and one for the C16 tells.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
