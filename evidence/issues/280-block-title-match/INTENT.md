# #280 Block-page titles match whole vendor titles, not a phrase anywhere

**Goal.** `detect_challenge` treats a title as a block page only when the whole title is a vendor's block-page title,
in any letter case: Cloudflare's `Just a moment...`, `Attention Required! | Cloudflare` and `Access denied` (alone or
followed by ` | ...`), Akamai's `Access Denied`, PerimeterX's `Access to this page has been denied.`, Distil's
`Pardon Our Interruption`. Today `BLOCK_TITLES.search` finds the phrase anywhere and in one case only, so a Stack
Overflow question titled `mysql - Access denied for user ...` is handed off as a challenge (exit 3, multiplier doubled
for 24 h) while Akamai's and PerimeterX's own block pages read as normal pages.

**Out of scope.** Frame-based (captcha iframe) detection, the multiplier and once-per-document counting (#166), the
status read (#276), localized vendor titles, any vendor not already listed except the two the issue names.

**Done when / proof.**
- Unit (`abx/tests/test_snapshot.py`, added lines only): the three ordinary titles from the issue return None; `Access
  Denied` and `Access to this page has been denied.` return a block page; the four titles the existing test lists still
  match. Main fails the new rows (red.txt), the branch passes (unit.txt).
- Integration (`stealth-check/t_abx.py`, added lines only): a [::1] page (paced) titled `mysql - Access denied for
  user 'root'@'localhost' (using password: YES) - Stack Overflow`, under its own agent and ABX_HOME: `abx open` exits
  0 with `ok`, `abx snapshot` exits 0, and pacing.json's multiplier stays 1. The existing challenge checks still pass.
- Docs: DESIGN-abx.md challenge section and abx/tests/CONTRACT.md name the whole-title, case-insensitive rule.

**Tier.** small: one regex and its call in one module (`abx/abx/page.py`), no CDP method, no new tell, easy to undo.
