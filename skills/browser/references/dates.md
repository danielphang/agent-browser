# Date and time fields, and calendars

## A date field you can type into

First try typing into the date textbox, `abx type <ref> "MM/DD/YYYY" --clear`, then `abx press Enter`, before you
open a calendar widget.

A native date or time field is a `Date`, `DateTime` or `InputTime` line in `snapshot --all`; the default snapshot
lists its parts (`spinbutton "Month Month"`, …). `type` on the field's ref starts at its first part. Type every part
in the order the field shows them, with a `/`, `:`, `,` or space between parts: `"03/2028"` for a month field,
`"02/16/2029 10:30 AM"` for a date and time field. At each separator, `type` moves to the next part when the part
before it still has focus. `type` exits 1 when a part does not show what was typed into it
(`error: the Month part of e4 shows "12" after "16" was typed into it`), when the text has more parts than the
field, and when the field ends with no value (`"02/31/2029"`, or a part the text left empty). Check the value with
`snapshot --all`.

On such a field, `not clickable (covered by button "Show … picker …")` means the page laid the field's own calendar
button over it, and `click` refuses that button as `(hidden)`. Reach the field's parts by keyboard: click the nearest
text field (a `textbox` line) before it, then `abx press Tab` until `snapshot --all` shows one of the date's parts
`(focused)`. With no text field before it, press `Tab` the same way before you click anything on the page (tested
only on a page just opened). Set each part with `abx press ArrowUp` or `ArrowDown` (`Tab` to the next), then check
the value with `snapshot --all`.

A field the snapshot marks `(readonly)` takes no typing: click it and pick the date in the calendar. A field whose
page hides all of its parts (`cannot type into … (date or time field shows no part)`) takes no typing either: take a
`snapshot` and use the date picker or text field the page shows for it.

## A calendar that opens when you click the field

`abx click <field ref>`, then `abx snapshot`. Find the day by its full date: on a calendar whose cell shows `15`,
`abx snapshot --find "February 15"` lists the day's cell, then its button indented under it:
`- gridcell "Choose Monday, February 15th, 2027" [e219]` and `- button "Choose Monday, February 15th, 2027" [e220]`.
Click the button's ref.

A day you cannot pick shows `(disabled)` only on its button line
(`- button "Not available Thursday, December 17th, 2026" (disabled) [e94]`); its gridcell line has no mark. A click
on that day can still print `ok` while the page ignores it.

To reach another month, click the calendar's Next (or Previous) month button, then `snapshot` again before you click
a day: a calendar can reuse its day buttons for the new month, so a ref from before the change can click another date
and still print `ok`. For a range, click the first day, then the last; the calendar may close after the last. Then
`abx snapshot` and read the dates the page took from the field's value:
`- textbox "Check-in – Check-out" = "Feb 15, 2027 – Feb 18, 2027" (readonly) [e3]`.

A date picker's days are `gridcell` lines (`- gridcell "8" (disabled) [e12]`).
