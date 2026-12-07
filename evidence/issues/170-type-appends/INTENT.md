# #170 intent (coder r1, burn-down loop 4)

**Goal.** `abx type <ref> "<text>"` without `--clear` adds the text at the end of what the field already holds (an
input, a textarea, a contenteditable), instead of wherever the random click point left the caret. With `--clear` it
still replaces the content, and each clear key is held 50-120 ms like `press`'s keys (TELLS C6), not 15-45 ms. An
empty field gets exactly the keys it gets today.

**Out of scope.** Where the click lands (`human.click_point` stays random inside the inner 60 %); the per-character
key events and timings of `type_text`; date/time inputs, which have no free caret and whose value an arrow changes
(they keep today's behaviour); `select`; new CDP methods (none: `commands` is a parameter of the allowlisted
`Input.dispatchKeyEvent`); real websites; port 9222 and the agent or everyday Chrome.

**Done when / proof.**
- Unit (`abx/tests/test_type.py`, red at the tests commit, green on the fix): after the click and before the first
  character, a field holding text gets the chord the page names (Meta+ArrowRight with `moveToRightEndOfLine`, or
  Meta+ArrowDown with `moveToEndOfDocument`); an empty field gets only the text's keys; `--clear` sends no arrow; each
  key before the text is held 50-120 ms and every gap between those keys is 50-120 ms, on a clock only abx's sleeps
  move.
- Real CLI on local pages (`stealth-check/t_abx.py`, `www/fields.html`): three runs of `abx type <ref> " near me"` on
  an input holding `San Francisco golf courses` all read back `San Francisco golf courses near me`; three runs on a
  textarea and a contenteditable append; a number field appends and is not stepped; an ARIA combobox that takes
  ArrowDown to pick a suggestion appends and picks none; `type "hello"` then `type " world"` into the empty box reads
  back `hello world`.
- Main vs branch with the same commands (`r1-coder/repro.py`, throwaway headless Chrome, real CLI): main scrambles,
  the branch appends.
- Full unit suite green; one integration run (lane A).

**Tier.** high by the skill's definition (input behaviour: `type` sends a new chord before the text). No new CDP
method, no real site, so no acceptance run. The design note is the issue's "Proposed fix" plus the Design section
below; this role has no subagent tool, so the r1 verifier and reviewer are its first independent readers.

## Design
- Data: one page question, `END_KEY_JS` in `abx/abx/page.py`, run on the ref like `FOCUS_JS`: for the focused element
  (open shadow roots crossed, `:read-write`) that holds text, the chord that puts the caret after it, else `''`.
  `Meta+ArrowRight` for a text, search, url, tel, email, password or number input and for any `role=combobox` field;
  `Meta+ArrowDown` for a textarea or contenteditable; `''` for a date/time input.
- Why two chords (deviation from the issue's Cmd+ArrowDown everywhere): both end a one-line field, but an ARIA
  combobox takes ArrowDown to move to a suggestion (WAI-ARIA APG pattern) and its handler may ignore metaKey, while a
  number input steps on ArrowDown and not on ArrowRight (`r1-coder/stepcheck.txt`). Only Cmd+ArrowDown reaches the end
  of multi-line text.
- `cmd_type`, after the focus check: `--clear` sends `human.clear_key_events()`; otherwise the named chord through
  `human.press_key_events` (#169's table gives its `commands`); then the text.
- Timing: `Tab.keys` is the chord sender; its default gap becomes 50-120 ms, the dwell `press` already passed by
  hand, so `press`, `--clear` and the new chord share it and `press` drops its explicit argument. `type_text` keeps
  its 15-45 ms gaps around a character's own down/up (Shift lead and release) by passing them.
- Docs: SKILL.md says `type` appends and `--clear` replaces; DESIGN-abx.md, TELLS.md (C6, C19) and DECISIONS.md
  record the chords and the timing.
