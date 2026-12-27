# #279: `abx type` refuses characters newer than Python's Unicode tables

**Goal.** `abx type` types any character a person could put in a text field, including emoji and symbols that
are newer than the Unicode tables of the Python running abx (U+1FAE9 🫩 and U+1FADF, U+1FAEA from Unicode 16/17,
the Saudi riyal sign U+20C1). Today `key_for_char` (abx/abx/human.py) accepts a character only when
`str.isprintable()` says so, and Python calls every code point it does not know (category Cn) unprintable, so
`abx type e30 "so tired 🫩"` exits 2 with a false "not a single printable character". The fix refuses by what the
check is for: control (Cc), format (Cf), surrogate (Cs), private-use (Co), line and paragraph separators (Zl, Zp).
Everything else, Cn included, is text; a character with no US key keeps today's no-key event pair (`code ""`,
keyCode 0).

**Out of scope.** The event shape for non-ASCII characters (#10, TELLS C15), the refusal of private-use
characters and of format characters such as ZWJ, the error wording, and `abx select` (it types only the ASCII
prefix of an option). No CDP method changes.

**Done when / proof.**
- Unit (abx/tests/test_human.py, added in the tests commit): U+1FAE9, U+1FADF, U+1FAEA and U+20C1 give the
  no-key keyDown(text)/keyUp pair; U+2028, U+2029, a lone surrogate and a private-use character still raise
  (tab, newline, NUL and ZWJ already do in `test_unprintable_chars_raise`); `abx type e30 "so tired 🫩"` parses.
  Red on main, green on the branch; full unit suite green.
- Integration (stealth-check/t_abx.py, new check on index.html's Name field): `abx type <field> "so tired 🫩 ⃁"`
  exits 0, the field holds exactly that text, and both new characters arrive as trusted keydowns with `code ""`,
  keyCode 0. Every check that passes on main still passes.
- Reproduction on main: r1-coder/repro-main.txt.

**Tier.** small: one predicate in one module, no new CDP method, no new event shape (the characters take the
existing no-key path), easy to undo.
