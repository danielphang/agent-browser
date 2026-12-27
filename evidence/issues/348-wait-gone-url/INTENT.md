# Issue #348: `abx wait --gone` and `--url`

- **Goal**: `abx wait` can wait for a spinner's text to leave the page (`--gone TEXT`) and for the tab's URL to
  contain a string (`--url TEXT`, a `history.pushState` change included), as well as for text to appear (`--text`).
  Exactly one of the three is given; zero or two are a usage error (exit 2). A timeout exits 1 and names what is
  still there.
- **Out of scope**: the cost of text reads on big pages (#218); any new CDP method; changes to `--text` matching or
  to the settle after an act.
- **Done when / proof**:
  - On `stealth-check/www/spinner.html`, after `click` Search, `abx wait --gone "Searching…"` exits 0 no earlier than
    the page's logged overlay removal and at most 0.5 s after it, in 3 of 3 fresh loads (`t_abx.py`).
  - After `click` Sort by price, `abx wait --url "sort=price"` exits 0 with `url=…?sort=price` no earlier than the
    page's logged pushState and at most 0.5 s after it: 2.5 s after the page's logged click when its 2 s timer fires
    on time (`t_abx.py`).
  - Both time out with exit 1 and a message that names what is still there; `abx wait` with no option or two exits 2
    (unit tests and `t_abx.py`).
  - The probe counts no input (clicks, keys, mouse moves, wheels) during either wait (`t_abx.py`).
  - Unit tests cover the parsing and the timeout messages; `skills/browser/SKILL.md`, `DESIGN-abx.md` and
    `README.md` describe both options.
- **Tier**: small. One module (`abx/abx/cli.py`, plus a one-argument change to `Tab.location`), read-only, the same
  isolated-world reads as `--text`. Coder writes the failing tests first.
