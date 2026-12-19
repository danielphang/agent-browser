# Issue #6 — native `<select>` dropdowns

**Goal:** an agent can choose an option of a native `<select>` with `abx select <eN> "<option>"`, using only trusted
input (a click and real key events), never script value setting; the page sees trusted keydowns on the select and a
trusted `change`, the option ends up chosen, and the native menu is not left open.

**Out of scope:** `<select multiple>` / list boxes (`size > 1`, refused: click the option instead), custom JS
dropdowns (already work with click), non-ASCII option text beyond its typeable prefix, real websites, the agent Chrome
on 9222.

**Done when / proof:**
- Unit tests (`abx/tests/test_select.py`) red before, green after: option matching, type-ahead stops once selected,
  menu closed by a second click only when open, unknown/disabled/non-select refused before any input, keyDown gaps
  under Chrome's 1 s type-ahead reset, no script value setting in abx source.
- On the local page `stealth-check/www/select.html` (throwaway Chrome): `abx select` exits 0 with `selected: "…"`,
  probe shows the value, trusted `input`+`change`, keydowns targeted at the select, no programmatic focus, no untrusted
  input; AX `expanded: False` afterwards (`r1-coder/proof.txt`); t_abx.py gains 3 `select:` checks for lane A.

**Tier:** high (input/stealth behaviour; no new CDP method). The screen is locked during this run, so the visible
macOS menu (NSMenu) case is not exercised.
