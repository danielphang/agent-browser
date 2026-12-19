# #169 intent (coder r1, burn-down loop 4)

**Goal.** `abx press` sends what Chrome on a Mac sends for a chord. The main key's down carries the editing commands
macOS binds to that chord (Cocoa's standard key bindings, as Playwright's `macEditingCommands` lists them, with the
`insert*` commands Chrome drops), so `Meta+ArrowUp` goes to the top of the page or field, `Meta+ArrowLeft` to the
start of the line, `Meta+Backspace` deletes to the line start. A key that types text (Enter, Space) carries its text
only when no modifier but Shift is held; with Alt, Control or Meta held it is a `rawKeyDown` with no text, so Chrome
fires no `keypress` (a real keyboard sends none for those chords). `type --clear` reads its `selectAll` from the same
table.

**Out of scope.** Keys `press` does not accept (letters, F-keys, Delete, Numpad); `type`'s per-character events
(Shift only, unchanged); the CDP method set (`Input.dispatchKeyEvent` is already allowlisted; `commands` is one of its
parameters); real websites; port 9222 and the agent or everyday Chrome.

**Done when / proof.**
- Unit (`abx/tests/test_human.py`): `press_key_events('Meta+ArrowUp')` main down has
  `commands == ['moveToBeginningOfDocument']` (and the other measured rows); only that event carries `commands`; for
  Meta/Control/Alt + Enter and Space no event has `text` and the main down is `rawKeyDown`; Shift+Enter keeps `'\r'`.
  Red at the tests commit, green on the fix.
- Local page, real CLI (`stealth-check/t_abx.py` on the new `www/keys.html`): after `abx scroll down 2000`,
  `abx press Meta+ArrowUp` brings scrollY to 0; in a textarea after typing `hello world`, `abx press Meta+ArrowLeft`
  puts the caret at 0; `abx press Meta+Enter` there shows the page keydown/keyup and no keypress.
- Repro on a throwaway headless Chrome (`r1-coder/repro.py`), main's `human.py` vs the branch's, same page: the
  issue's measurements before, fixed after; Escape still closes a modal dialog with its `cancelOperation` command.
- Full unit suite green; one integration run (lane A).

**Tier.** high by the skill's definition (input/stealth behaviour: the key events abx sends change). No new CDP method,
no real site, so no acceptance run. The design note is the issue's "Proposed fix" plus the Design section below; this
role cannot spawn a fresh design reviewer, so the r1 verifier and reviewer are the first independent eyes on it.

## Design
- Data: one dict `_MAC_COMMANDS` in `abx/abx/human.py`, chord string -> space-separated commands, keyed like
  Playwright's table (`Shift+Control+Alt+Meta+<code>` in that order) so each row can be checked against the source.
  Rows: every row whose key is one `press` accepts, minus `insert*` commands (rows left empty are dropped), plus
  `Meta+KeyA: selectAll` for `type --clear`.
- `press_key_events`: chord = modifiers sorted into that order + the key's code; the main key's down gets
  `commands` when the chord has a row; text only when the held modifiers are a subset of {Shift}, else `rawKeyDown`.
  Modifier downs/ups and the main key's up are unchanged.
- No platform switch: abx is macOS-only (#24).
