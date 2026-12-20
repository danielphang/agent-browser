# #356 Autocomplete journey: type part of a place, wait for the suggestions, pick one

**Goal.** An agent types `San F` into an airport field, waits for the page's suggestion list and picks
`San Francisco, CA (SFO)`, so the form holds SFO and not the partial text. A new local fixture,
`stealth-check/www/autocomplete.html`, has three airport fields:

- (a) From: an ARIA 1.2 combobox. After a 300 ms debounce and a 400 ms fake fetch it shows a `role=listbox` popup
  in a portal at the end of `<body>`. The popup closes on blur. ArrowDown marks the next option, Enter picks it,
  and a pick writes the hidden `<input name=airport_id>`.
- (b) To: a combobox built from `<div>`s in the style of react-select. Its options have no role.
- (c) Stopover: an `<input list=…>` with a `<datalist>`.

`#result` shows each field's committed id and city (`SFO / San Francisco, CA`) and a log of every pick.
`stealth-check/t_abx.py` drives the three fields with abx. `skills/browser/SKILL.md` says `select` is for native
`<select>` dropdowns only and gives a recipe for suggestion lists and custom dropdowns, which closes #206.

#345 is merged as `type --settle` (3ca93db0), so the journey types with `--settle` and then runs the issue's
`wait --text`.

**Out of scope.** abx code (the `not a <select>` message in `abx/abx/page.py` stays). Settling after `type` (#345,
merged). Suggestions in real search boxes (#227, needs the user). Real websites.

**Done when / proof.**
- Red first: the new t_abx.py checks, committed alone, fail with no fixture in the tree (`r1-coder/red.txt`).
- Fields (a) and (b): `type <ref> "San F"`, `wait --text "San Francisco"`, `snapshot`, `click <option ref>` leaves
  `#result` at `SFO / San Francisco, CA`, 3 of 3 fresh loads each.
- Field (a): after the list shows, `press ArrowDown` then `press Enter` reaches the same result, 3 of 3 fresh loads.
- Field (c): the evidence records whether the snapshot lists the datalist's suggestions. If it does not, the check
  asserts that typing the full value commits it, and SKILL.md says to type the full value.
- In those loads the probe saw only trusted events, the keydowns are the typed characters plus the pressed keys, and
  the page logged no pick before the click or Enter.
- The full t_abx.py run passes, with the probe-wide checks reading the autocomplete loads. Unit suite green.
- SKILL.md: `select` is for native `<select>` only; a recipe for suggestion lists and custom dropdowns.

**Tier.** small: one fixture, one t_abx.py section, SKILL.md text; no abx code, no new CDP method. The coder writes
the failing checks first. The screen was locked at start (`r1-coder/screen-state-start.txt`), so the focus checks of
the integration run will be not-exercised.
