# #360 `abx press`: printable characters, Delete and chords; browser shortcuts refused

**Goal.** An agent presses `/` to focus a site's search, `?` to open its help, `Meta+k` to open a command palette,
`Delete` to remove a selected row and `Meta+b` to bold a word. `abx press` takes one printable character, alone or
after modifiers (`/`, `?`, `k`, `Meta+k`, `Control+Shift+T`), and `Delete`, besides the 13 named keys it takes today.
A character goes on the key `human.key_for_char` gives it, and Shift is held when the character needs it, as `type`
does. A chord with Meta, Control or Alt sends no text and no keypress (TELLS C19). `press` refuses eight chords that
Chrome keeps for itself (Meta+T, Meta+W, Meta+L, Meta+N, Meta+Q, Meta+R, Meta+Shift+T, Meta+comma) as a usage
error: exit 2, nothing sent, and a message that says abx does not send browser shortcuts.

**Out of scope.** New macOS editing commands (`human._MAC_COMMANDS` gains no row). `abx/abx/cli.py`. Keys outside
one printable character, `Delete` and the 13 named keys (F-keys, Insert). Which editing command Chrome on a Mac
sends with each new chord: that needs a real keyboard (#224). Real websites.

**Done when / proof.**
- Red first: the new unit tests and t_abx.py checks, committed alone, fail at the tests commit
  (`r1-coder/red.txt`).
- On a new local fixture, `stealth-check/www/shortcuts.html` (loads probe.js, does not scroll), the page's own
  listener shows the expected key, code and keyCode for `/`, `?`, `k`, `Meta+k`, `Delete` and `Control+Shift+T`.
  `?` comes wrapped in Shift. The Meta and Control chords show no keypress.
- With nothing focused, `/` focuses the search box, `Meta+k` opens the palette (`role=dialog`) and `Delete` removes
  the selected row.
- Each of the eight reserved chords exits 2 and the probe shows no keydown; unit tests cover every one.
  `abx press Foo` still exits 2.
- `skills/browser/SKILL.md`'s `press` entry lists what is accepted and what is refused.
- The unit suite and the full t_abx.py run pass (lane A2: CDP 9350, web 8871).

**Tier.** high by the workflow's list (input behaviour: new key events), with the issue body as its design note. No
new CDP method: every key goes out through `Input.dispatchKeyEvent`, as today. The coder writes the failing tests
first. The screen was locked at start (`r1-coder/screen-state-start.txt`), so the focus checks of the integration
run will be not-exercised.
