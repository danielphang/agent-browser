# Suggestion boxes, dropdowns, sliders and forms

## A box that suggests matches as you type, or a dropdown the page builds

This covers a "Where to?" or search box that lists matches as you type, and a dropdown the page builds itself.

1. `abx type <ref> "San F" --settle`, then `abx snapshot`. With `--settle`, `type` waits after the last key until the
   page stops changing (1.5 s or more), so the snapshot lists the suggestions: `option` lines under a `listbox`,
   which may come last in the snapshot, or `StaticText` lines by the field when the page gives them no role. Plain
   `type` returns at its last key, and a snapshot taken at once can miss a list the page shows a moment later.
2. If the one you want is not listed yet, run `abx wait --text "San Francisco"` (the words you expect), then
   `abx snapshot` again.
3. Pick it with `abx click` on its line's ref, or `abx press ArrowDown` until a `snapshot` marks its `option` line
   `(selected)`, then `abx press Enter`.
4. `abx snapshot` and check the field. It must hold the whole name
   (`- combobox "From" = "San Francisco, CA (SFO)"`, or the name on a `StaticText` line just before the field), not
   the letters you typed. Its list must be gone: no suggestion line left, and no `expanded` on the field's line. If
   the list is still open, pick the suggestion.

A dropdown that opens on a click: `abx click` it, `abx snapshot`, then click the option's line. `abx select` works
only on a native `<select>`; any other `combobox` gets `error: cannot select (not a <select>)`.

If the snapshot lists nothing and `abx wait --text` times out, the field may take its list from a `<datalist>`, which
the snapshot does not show: type the full value with `--clear`, then `abx snapshot` and check that the field holds it.

## Sliders

A price or distance filter: each thumb is a `slider` line with its value, `- slider "Max price" = "500" [e7]`, and a
range with two thumbs has one line per thumb.

1. `abx click` the thumb's ref; the next snapshot marks it `(focused)`.
2. Set the value with keys: `abx press Home` moves it to its lowest value and `End` to its highest, `PageUp` and
   `PageDown` move it a big step, and `ArrowRight` and `ArrowLeft` one small step.
3. After each key, `abx snapshot` and read the value on the thumb's line. Stop when it reads the value you want.

On a range with two thumbs, each thumb may stop at the other's value: `Home` on the upper thumb can leave it at the
lower thumb's value. A thumb that the snapshot after the click does not mark `(focused)`, or whose value stays the
same after a key, takes no keys: drag it with `abx drag <thumb ref> --by <px> 0` (a positive number moves it right),
`abx snapshot`, and read the value. Drag again a shorter distance until it reads the value you want.

## Forms in steps

A form with a Next button per step, then a review page:

- A choice can add fields, such as a State dropdown after United States or a text box after Other, so take a
  `snapshot` after each `select` or click on a choice.
- A field the site checks when you leave it shows its error a moment later: after `type`, `abx press Tab`, then
  `abx snapshot`. The message is listed as text on the line under the field, which may be marked `(invalid)`.
- To go to the next step, click Next, never `abx press Enter`: Enter in a field can send the whole form from an
  earlier step and skip the review page.
- Read the review page with `abx text` and stop there: Submit is a commit, so ask the user (Rules, Autonomy).

A submit that prints `ok` with the same `url=` may have been refused by the browser's own form check (its "Please
fill out this field" bubble is in neither `snapshot` nor `text`): look for `(invalid)` fields and empty `(required)`
ones, fix them, and submit again. `(invalid)` shows before any submit too (a bad email, an unticked required box), so
it is no sign that a click did anything.

A `(disabled)` button often waits for the form to be complete: look for an empty `(required)` or an `(invalid)`
field before you retry, or run `abx wait --ref <eN> --state enabled`.

## Settings with a Save button

`snapshot` marks a `switch` line `(checked)` when the switch is on. Click the switch, `abx snapshot` to see
`(checked)`, then click Save. Confirm the save by its message with `abx wait --text "Saved"` (use the page's own
words) as the next command after that click: a page may remove the message a few seconds after it shows it, so a
`wait` that runs after other commands can miss it.
