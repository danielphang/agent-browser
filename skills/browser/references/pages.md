# Covered clicks, menus, long lists and other page patterns

## Popups, cookie bars and covered clicks

Close a popup or cookie bar with its visible close button first: clicks behind an overlay fail with
`not clickable (covered by …)`. When abx can tell what covers the element, it names it, with its close button's ref
when it has one: `not clickable (covered by dialog "2027 Links Card" (close: e289))`. Run `abx click e289`, then retry
the original click. A bare `(covered by div)` means abx could not tell: take a `snapshot` or a screenshot.

abx scrolls a target out from under a sticky header or a fixed bottom bar by itself, so a `covered by …` error is
usually a popup or banner to close. An open modal dialog blocks the rest of the page:
`(covered by dialog "<name>")`.

A modal dialog on screen is listed first in the snapshot, right after the `<url> · <title>` line, followed by a
`--- (dialog open: the rest of the page is behind it) ---` line and then the page. A drawer marked modal but closed
off-screen, and a non-modal dialog (a chat box), stay where they are in the page.

## Menus that open on mouseover

When a menu's items are missing from the snapshot until you point at the menu: `abx hover <menu ref>`,
`abx snapshot`, then `abx click <item ref>`. Any other pointer command (a click elsewhere, a scroll) moves the pointer
away, and the menu may close.

- If clicking an item says `not clickable (hidden)`, the menu opened below the bottom of the screen and closed when
  the click scrolled: `abx scroll down` until the menu sits mid-screen, then hover and click again.
- If it says `not clickable (covered by …)`, the menu closed while the pointer moved to the item, and nothing was
  clicked: hover the menu again (each level of a nested menu), `snapshot`, and click again.
- If `hover` on an item of a nested menu says `not clickable (hidden)`, its parent menu closed on the way: hover the
  parent again first.

## Long lists, lists that load as you scroll, and grids

`text` returns only what the page has rendered so far. `abx scroll down 20000`, run `text` again, and repeat until
the number of results stops changing.

For a list in its own pane (results beside a map, a mail-style list), `abx hover` one of its rows first, then scroll:
a plain scroll wheels mid-page. This does not work for a list inside an iframe (refs like `f2e5`), where scroll still
wheels mid-page: if the count stops changing there, say the list may be incomplete.

A grid or table that gives its row count (`aria-rowcount`) gets a line of its own: `- grid "Players" (rows 1-30 of 500) [e12]`. It has
drawn only those rows; the others are in neither `snapshot` nor `text`. `abx hover` one of its cells,
`abx scroll down`, then `snapshot` (or `text`) again, and repeat until the range reaches the last row. After a scroll
it may show `(rows 1, 64-92 of 500)`: its header row and the rows now in view. `of unknown` means the page does not
know the total, and `(500 rows)` alone means its rows carry no row numbers. Grids inside an iframe never show a range.

## Strips, carousels and boxes that clip

`click` swipes a strip that scrolls sideways (dates, time slots, cards, a wide table) to an item scrolled out of it.
A carousel that snaps slide by slide may not move for that swipe: if an item in one stays `(off-screen)`, use its
next or previous buttons. `(scrolled out of its container)` means a box around the element that clips and does not
scroll shows none of it (a carousel that moves only by its arrows, a collapsed panel): use that box's own arrows or
open the panel, then `snapshot` again. An element partly shown (a title cut off with "…", the last card of a strip)
is clicked on the part you can see.

## Clicks that navigate late, links and new tabs

Some buttons navigate only after a script delay. `click` and `press` wait 1.5 s for the URL to change; if the page
still looks unchanged afterwards, `abx snapshot` again a moment later before you conclude the click failed.

A link's `-> <url>` may redirect elsewhere or open a new tab: trust the `url=` and `new tab:` lines. A script that only
changes the address (a filter, a `#section`) keeps the refs of the page.

A results list that opens each result in a new tab: read the result, then `abx back` closes that tab and returns you
to the list. If that fails, `open` the list URL again; it is the one page you may `open` that the user did not give
you.

## Iframes

Content inside iframes (embedded booking or payment widgets), and in a page an `<object>` or `<embed>` shows, is listed
under an `- iframe "<name>" -> <url>` line, one level deeper, with refs like `[f2e5]`. Use them exactly like `eN`
refs: `abx click f2e5`, `abx type f2e7 "text"`, `hover`, `select`. Content in a scaled or rotated iframe is refused as
`(transformed iframe)`: click it by point from a screenshot. Captcha frames are never listed; they give the
`challenge:` hand-off (exit 3).

## The pointer

If the user moves their own mouse over the agent window, the pointer may appear to jump. Harmless.
