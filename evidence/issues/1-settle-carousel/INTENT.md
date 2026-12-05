# Issue #1 — settle times out on pages with carousels

**Goal:** a page whose only ongoing changes are a rotating carousel/ticker (text swapping in place, element count
unchanged) settles within ~1–2 s of load instead of hitting `settle: timeout` (20 s on open, 10 s on every act).
Pages that are still rendering (rows/results added after load — the SPA case `innerText` length was chosen for) must
still be waited for.

**Out of scope:** carousels that keep adding/removing DOM elements forever (not seen locally; would need the real
site to characterise); the real site baylandsgolflinks.com (no real sites in this loop); new CDP methods; pacing,
snapshot, click logic.

**Done when / proof:**
- Unit tests (`abx/tests/test_settle.py`, fake clock + fake page): a page with oscillating text length and a fixed
  element count settles in <= 2 s; a static page still settles in <= 1 s; a progressively rendering page (elements
  added every 250 ms for 2.5 s) does not settle before the growth stops; nav_s is still honoured. Red run before the
  change, green after (`r1-coder/red.txt`, `r1-coder/pytest.txt`).
- Integration (`stealth-check/t_abx.py`): new local page `stealth-check/www/carousel.html` (text rotates every 250 ms)
  — `abx open` returns `ok` with no `settle: timeout` in < 4 s wall clock (includes uv start-up); the existing
  `settle: progressive page complete before snapshot` (slow.html) and `delayed render` checks still pass
  (`r1-coder/integration.txt`).
- No test file from the tests commit changed afterwards (`r1-coder/tests-diff.txt` empty).

**Tier:** small/standard — one function in `abx/abx/page.py`, no new CDP method, behaviour change on every act's
settle (documented in DESIGN-abx.md).
