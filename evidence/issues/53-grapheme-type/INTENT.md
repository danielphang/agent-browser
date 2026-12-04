# #53 — abx type: one keystroke per grapheme cluster

**Goal.** `abx type` sends one keyDown(text)+keyUp per user-perceived character (grapheme cluster) instead of per
code point: `❤️` (U+2764 U+FE0F), `é` written as e + U+0301, `👍🏽`, flags (`🇯🇵`) and ZWJ sequences (`👨‍👩‍👧`) go in as
one keystroke each, so a variation selector or combining mark never gets a keydown of its own, and ZWJ text is no
longer refused with exit 2. Single-code-point characters keep today's events (accented letter on its base key, CJK
and emoji with no physical key).

**Out of scope.** IME composition events (C15 residual stays accepted); `Input.insertText` or any new CDP method;
keyboard layouts; `abx press`.

**Done when / proof.**
- Unit tests (written first, red on main): clustering of the cases above; one keyDown with `text` = the whole cluster
  per cluster; the CLI accepts ZWJ text and still refuses `\t`/`\n`.
- Spike in a throwaway Chrome (local page only) recording what Chrome fires for a keyDown whose text is a surrogate
  pair / multi-code-point cluster / ZWJ sequence, including the keypress charCode and any CDP text-length limit.
- Integration (`stealth-check/t_abx.py`) still passes, if this lane may run it.

**Tier.** standard (input/stealth behaviour; no new CDP method). Run as coder-writes-test-first per the brief.
