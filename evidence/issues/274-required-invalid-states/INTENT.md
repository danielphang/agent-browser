# #274 Snapshot shows `required` and `invalid`

**Goal.** When a form submit does nothing because Chrome's own validation refused it, the next `abx snapshot` says
which field stopped it. Chrome already puts `required` and `invalid` on the AX nodes abx reads; `_extra` drops them
because `page.STATES` does not list them. After this change a required field prints `(required)` and a field Chrome
reports invalid (`aria-invalid=true`, an unticked required checkbox, an email holding `abc`) prints `(invalid)`.

**Out of scope.** Reading Chrome's validation bubble text (browser UI, not in the AX tree); any new CDP method;
changing what `click` prints after a refused submit; `invalid` values other than "true" ("spelling", "grammar" stay
silent, as `_extra` already prints only True, "true" and "mixed").

**Done when / proof.**
- `abx/tests/test_snapshot.py`: AX nodes carrying `required: true`, `invalid: "true"` and `invalid: "false"` print
  `(required)` and `(invalid)` on the first two lines only; the order with `focused` is fixed.
- `stealth-check/t_abx.py`: on a local form (`stealth-check/www/required.html`), a click on its submit button that
  Chrome blocks leaves the url unchanged, and the next `abx snapshot` marks the empty required Name and the invalid
  email.
- The captured fixtures (`ax_fields.json`, `ax_roles.json`, `ax_dates.json`) print exactly what they printed before:
  the existing tests stay green, untouched.

**Tier.** small: one tuple in one module, no CDP method, no input or stealth behaviour, easy to undo.
