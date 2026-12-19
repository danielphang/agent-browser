# #273 `wait --text` and whitespace: intent

- **Goal**: `abx wait --text "<s>"` finds text that is on the page even when the page separates its words with a
  no-break space, a line break (`<br>`, block boundaries) or the tab innerText puts between table cells. Any run of
  whitespace on either side counts as one space, so a string copied from `abx snapshot` (which collapses whitespace in
  names) or from `abx text` (which prints U+00A0 and tabs raw) matches. Applies to the page's own text and to each
  listed frame's, since both go through the same expression.
- **Out of scope**: `abx text` output (stays raw, as the issue says); `snapshot` naming; case-insensitive matching;
  sharing one collapse helper across `_name`, `pick_option` and `select` (separate refactor).
- **Done when / proof**: on a local `stealth-check/www/` page with `Price:&nbsp;$45`, a `<br>` inside a heading and a
  button, and a two-cell table row, `abx wait --text` with each string copied from `abx snapshot` exits 0 within a
  second (integration, throwaway Chrome on 9335), while main times out on the same commands (saved run of both).
  A unit test drives `cmd_wait` through a fake CDP whose `Runtime.evaluate` runs the expression in a real JS engine
  (node) on a page with that text: red on the tests commit, green after. A t_abx.py check, and a SKILL.md sentence
  that any run of whitespace matches one space.
- **Tier**: small (one function in `abx/abx/cli.py`, easy to undo; no new CDP method, no input or stealth change).
