# Issue #10 — type non-ASCII text (accents, emoji, CJK)

**Goal.** `abx type` types any printable Unicode character (accented Latin letters, €, emoji, CJK) instead of
refusing everything outside printable ASCII with exit 2. Each character is still one trusted
`Input.dispatchKeyEvent` keyDown (carrying `text`) + keyUp, so the page sees keydown → keypress → beforeinput/input
(`inputType: insertText`) → keyup, `isTrusted: true`. No new CDP method; `Input.insertText` stays forbidden.

**Key shape chosen** (spike: `r1-coder/spike-variants.txt`, throwaway Chrome 158 on port 9341):
- accented Latin letter whose Unicode decomposition starts with an ASCII letter (é, Ñ, ü, ç): the key of its base
  letter, as a keyboard layout that has the letter on that key reports it — `key: "é"`, `code: "KeyE"`,
  `keyCode: 69`; capitals get Shift around them like ASCII capitals.
- anything else printable (東, 😀, €, ß): `key: <char>`, `code: ""`, `keyCode: 0` (no physical key claimed).
- Rejected: `key: "Process"`/keyCode 229 (IME look) — Chrome then also fires a `keypress` with key "Process", which a
  real IME never produces (spike variant C). A real IME/dead-key sequence on macOS goes through composition events,
  which `dispatchKeyEvent` cannot produce; documented as a residual tell in TELLS.md.
- Still refused (exit 2, nothing typed): non-printable characters (tab, newline, control and format chars like ZWJ).

**Out of scope.** Composition (IME) events, `Input.imeSetComposition`, per-layout physical key maps, `abx press` of
non-ASCII keys, ZWJ emoji sequences.

**Done when / proof.**
- Unit: `abx/tests/test_human.py` new tests for é / Ñ / 東 / 😀 / € events and refusal of `\t`, `\n`, ZWJ — red before,
  green after (`r1-coder/red.txt`, `r1-coder/unit.txt`).
- Integration (local probe, throwaway Chrome on 9335): new t_abx.py check types "José Ñoño 東京" into the probe's
  Name field; probe log shows value == text, one trusted keydown per char, and every beforeinput/input has
  `inputType: insertText` with no composition events (`r1-coder/integration.txt`, `probe-abx.jsonl`).

**Tier.** high (input/stealth behaviour), but no new CDP method and no real site; no acceptance run needed.
