---
name: browser
description: Browse the web in the user's real, visible Chrome (the agent window, with the user's logins) using the `abx` CLI. Use this for ANY task that needs a website - looking something up on a site, reading a page, searching, filling in forms, checking availability/prices/bookings, logging in with the user's existing session - instead of curl, WebFetch or fetch(). Built to avoid automation tells; gives focus back to the user after each command.
---

# browser — drive the agent Chrome with `abx`

`abx` drives a dedicated, visible Chrome window ("the agent window") the way a person would: real mouse paths, real
key presses, wheel scrolling, human pacing. It gives keyboard focus back to the user after each command; a tab the
page opens after a command returned can leave the agent window in front until the user switches away. You see the page
through `snapshot` (an outline with refs) and `text`, and act with `click`, `type`, `press`, `scroll`, `open`, `back`,
`forward`.

## Setup (once per shell call)

abx runs on macOS only. If it prints `error: abx supports macOS only`, stop and tell the user this machine
can't use the browser skill; don't try to drive Chrome another way.

The `abx` project lives in `abx/` at the root of this repository. `realpath "<this skill's directory>/../.."` prints
that root; `<root>` below stands for it. Use `realpath`, not the bare `../..`: this skill is often loaded through the
`.claude/skills/browser` link, and two levels above the link is `.claude/`.

- If `command -v abx` finds it, use `abx …`.
- Otherwise run it through uv: `uv run --project "<root>/abx" abx …`
  (from the repo root: `uv run --project abx abx …`). The examples below write just `abx`.
- To put it on PATH permanently (ask the user first): `uv tool install --editable "<root>/abx"`.

Chrome: the first command starts the agent Chrome if it isn't running (profile `~/.agent-chrome`, port 9222) and
gives focus back to whatever app the user was in. Don't start, quit or reconfigure Chrome yourself: on
`error: port N is in use by another program …` or `error: Chrome pid P already runs profile …`, abx started
nothing; give the user that line and stop.
Each agent gets its own window, remembered between commands. Run **one abx command per shell call** and read its
output before the next one.

## The loop: observe → act → verify

1. `abx open <url>` — only for the start URL the user gave you (or a list `back` could not return to, or the page
   of a tab that crashed). Never guess URLs.
2. `abx snapshot` — read the outline; pick the element's ref (`e123`).
3. Act on that ref: `abx click e123`, `abx type e45 "text"`, `abx press Enter`.
4. Verify: read the act's output (`url=… title=…`, `new tab: …`), then `abx snapshot` (or `abx text`) again.
   Refs name elements of the page your snapshot read. Once a new page loads in the tab, or in the iframe a ref is in
   (a link, `open`, a reload, even of the same URL), they are refused; a script that only changes the address (a
   filter, a `#section`) keeps them. Take a new snapshot after every navigation.
5. Repeat. On app-like pages that render after load (booking widgets, search results, "Loading…"),
   use `abx wait --text "<something you expect>"` before the snapshot. While the page shows a "Searching…" or
   "Loading…" message, `abx wait --gone "Searching…"` waits until it has gone. When the button you want shows
   `(disabled)` until the page enables it, run `abx wait --ref <eN> --state enabled` before you click it.
   Some buttons navigate only after a script delay: `click`/`press` wait 1.5 s for the URL to change, but if the
   page still looks unchanged afterwards, `abx snapshot` again a moment later before concluding the click failed.
   A link's `-> <url>` may redirect elsewhere or open a new tab; trust the `url=` / `new tab:` lines.

Common page patterns:
- **Popups, cookie bars:** close them with their visible close button first; clicks behind an overlay fail with
  `not clickable (covered by …)`. When abx can tell what covers the element it names it, with its close button's
  ref when it has one: `not clickable (covered by dialog "2027 Links Card" (close: e289))` — `abx click e289`,
  then retry the original click. A bare `(covered by div)` means abx could not tell: take a `snapshot` or a
  screenshot. abx scrolls a target out from under a sticky header or a fixed bottom bar by itself, so a
  `covered by …` error is usually a popup or banner to close, not something to scroll away.
- **Suggestion boxes and custom dropdowns** (a "Where to?" or search box that lists matches as you type, a dropdown
  the page builds itself): `abx type <ref> "San F" --settle`, then `abx snapshot`. With `--settle`, `type` waits
  after the last key until the page stops changing (1.5 s or more), so the snapshot lists the suggestions: `option`
  lines under a `listbox`, which may come last in the snapshot, or `StaticText` lines by the field when the page
  gives them no role. Plain `type` returns at its last key, and a snapshot taken at once can miss a list the page
  shows a moment later. If the one you want is not listed yet, `abx wait --text "San Francisco"` (the words you
  expect), then `abx snapshot` again. Pick it with `abx click` on its line's ref, or `abx press ArrowDown` until a
  `snapshot` marks its `option` line `(selected)`, then `abx press Enter`. Then `abx snapshot` and check the field.
  It must hold the whole name (`- combobox "From" = "San Francisco, CA (SFO)"`, or the name on a `StaticText` line
  just before the field), not the letters you typed. Its list must be gone: no suggestion line left, and no
  `expanded` on the field's line. If the list is still open, pick the suggestion. A dropdown that opens on a click:
  `abx click` it, `abx snapshot`, then click the option's line. `abx select` works only on a native `<select>` (see
  Commands). If the snapshot lists nothing and `abx wait --text` times out, the field may take its list from a
  `<datalist>`, which the snapshot does not show: type the full value with `--clear`, then `abx snapshot` and check
  that the field holds it.
- **Date fields:** first try typing into the date textbox — `abx type <ref> "MM/DD/YYYY" --clear`, then
  `abx press Enter` — before opening a calendar widget. A native date or time field (a `Date` or `InputTime` line in
  `snapshot --all`; the default snapshot lists its parts, `spinbutton "Month Month"`, …): `type` on the field's ref
  starts at its first part, so type every part in the order the field shows them, then check the value with
  `snapshot --all`. On such a field, `not clickable (covered by button "Show … picker …")` means the page laid the
  field's own calendar button over it, not a popup to close, and `click` refuses that button as `(hidden)`. Reach its
  parts by keyboard: click the nearest text field (a `textbox` line) before it, then `abx press Tab` until
  `snapshot --all` shows one of the date's parts `(focused)`. With no text field before it, press `Tab` the same way
  before you click anything on the page (tested only on a page just opened). Set each part with
  `abx press ArrowUp`/`ArrowDown` (`Tab` to the next), then check the value with `snapshot --all`.
  A field the snapshot marks `(readonly)` takes no typing (`cannot type into … (read-only input)`): click it and
  pick the date in the calendar. A field whose page hides all of its parts takes no typing either
  (`cannot type into … (date or time field shows no part)`): `snapshot` and use the date picker or text field the
  page shows for it (see Popup calendars).
- **Popup calendars** (a date field that opens a grid of days when clicked): `abx click <field ref>`, then
  `abx snapshot`. Find the day by its full date: on a calendar whose cell shows `15`,
  `abx snapshot --find "February 15"` lists the day's cell, then its button indented under it:
  `- gridcell "Choose Monday, February 15th, 2027" [e219]` and `- button "Choose Monday, February 15th, 2027" [e220]`.
  Click the button's ref. On such a calendar, a day you cannot pick shows `(disabled)` only on its button line
  (`- button "Not available Thursday, December 17th, 2026" (disabled) [e94]`), and its gridcell line has no mark.
  A click on that day can still print `ok` while the page ignores it.
  To reach another month, click the calendar's Next (or Previous) month button,
  then `snapshot` again before you click a day: a calendar can reuse its day buttons for the new month, so a ref
  from before the change can click another date and still print `ok`. For a range, click the first day, then the
  last; the calendar may close after the last. Then `abx snapshot` and read the dates the page took from the
  field's value: `- textbox "Check-in – Check-out" = "Feb 15, 2027 – Feb 18, 2027" (readonly) [e3]`.
- **Sliders** (a price or distance filter): each thumb is a `slider` line with its value,
  `- slider "Max price" = "500" [e7]`, and a range with two thumbs has one line per thumb. `abx click` the thumb's
  ref; the next snapshot marks it `(focused)`. Set the value with keys: `abx press Home` moves it to its lowest value
  and `End` to its highest, `PageUp` and `PageDown` move it a big step, and `ArrowRight` and `ArrowLeft` one small
  step. After each key, `abx snapshot` and read the value on the thumb's line. Stop when it reads the value you want.
  On a range with two thumbs, each thumb may stop at the other's value: `Home` on the upper thumb can leave it at the
  lower thumb's value. A thumb that the snapshot after the click does not mark `(focused)`, or whose value stays the
  same after a key, takes no keys: drag it with `abx drag <thumb ref> --by <px> 0` (a positive number moves it
  right), `abx snapshot`, and read the value; drag again a shorter distance until it reads the value you want.
- **Menus that open on mouseover** (items missing from the snapshot until you point at the menu):
  `abx hover <menu ref>`, `abx snapshot`, then `abx click <item ref>`.
  If clicking an item says `not clickable (hidden)`, the menu opened below the bottom of the screen and closed
  when the click scrolled: `abx scroll down` until the menu sits mid-screen, then hover and click again.
  If it says `not clickable (covered by …)`, the menu closed while the pointer moved to the item (nothing was
  clicked): hover the menu again (each level of a nested menu), `snapshot`, and click again. If `hover` on an item
  of a nested menu says `not clickable (hidden)`, its parent menu closed on the way: hover the parent again first.
- **Long or lazy-loaded lists:** `text` returns only what is rendered so far. `abx scroll down 20000`, run `text`
  again, and repeat until the number of results stops changing. For a list in its own pane (results beside a map,
  a mail-style list), `abx hover` one of its rows first, then scroll: a plain scroll wheels mid-page, not there.
  This does not work for a list inside an iframe (refs like `f2e5`), where scroll still wheels mid-page: if the count
  stops changing there, say the list may be incomplete. A `grid` or `table` line ending in `(rows 1-30 of 500)` has
  drawn only those rows: `abx hover` one of its cells, `abx scroll down`, then `snapshot` (or `text`) again, and
  repeat until the range reaches the last row.
- **Settings with a Save button:** `snapshot` marks a `switch` line `(checked)` when the switch is on. Click the
  switch, `abx snapshot` to see `(checked)`, then click Save. Confirm the save by its message with
  `abx wait --text "Saved"` (use the page's own words) as the next command after that click. A page may remove the
  message a few seconds after it shows it, so a `wait` that runs after other commands can miss it.
- **Forms in steps** (a Next button per step, then a review page): a choice can add fields, such as a State
  dropdown after United States or a text box after Other, so `abx snapshot` after each `select` or click on a
  choice. A field the site checks when you leave it shows its error a moment later: after `type`, `abx press Tab`,
  then `abx snapshot`. The message is listed as text on the line under the field, which may be marked `(invalid)`.
  To go to the next step, click Next, never `abx press Enter`: Enter in a field can send the whole form from an
  earlier step and skip the review page. Read the review page with `abx text` and stop there: Submit is a commit,
  so ask the user (Rules, Autonomy).

Example (illustrative refs):
```
$ abx open https://example.com/
ok
url=https://example.com/ title=Example Domain
$ abx snapshot
ok
https://example.com/ · Example Domain
- heading "Example Domain" [e7]
- StaticText "This domain is for use in illustrative examples in documents." [e9]
- link "More information..." [e12] -> https://www.iana.org/domains/example
$ abx click e12
ok
url=https://www.iana.org/help/example-domains title=Example Domains
```

## Output and exit codes

Line 1 of stdout is `ok` or `error: <reason>`; details follow. Half an emoji that the page itself cut off prints as
`\ud83d` (or another `\udXXX`): that is the page's text, not an abx error. Usage errors (exit 2) are the exception:
they print only a usage message on stderr, before Chrome is touched. Waits caused by pacing are printed on stderr
before they start (`paced: waiting 4.2s`) — that is normal, don't work around it. Each site also has a budget per
window (by default at most 5 acts per 10 s, 20 per minute, 120 per 10 min, 400 per hour, 2000 per day); when one is
used up the next act waits and says why (`paced: waiting 312.0s (cap 120 per 10m on example.com)`). A long task or
`/loop` on one site will slow down; that is intended — don't spread one site over several agents to get around it.
If a page answers "too many requests" or "unavailable" (HTTP 429/503), the act prints `backoff: HTTP 429 from
<site>; the next act there waits 131s` and the next act on that site sleeps that long (2 min, doubling up to 30 min if
it happens again; `paced: waiting 131.0s (backoff after HTTP 429/503 on <site>)`). A block page (exit 3) can carry
the same `backoff:` line; the hold still applies after the user clears the check. Don't retry sooner (not with curl
or another agent either): an early retry is what gets you blocked. `back` and `forward` count on the site they go to,
so leaving that site with either does not wait and going to it does. An act sleeps at most 9 min for pacing: run act
commands with a 10-minute timeout (`timeout: 600000` on the Bash tool), because a wait killed by a timeout still
counts against the budget. A longer wait (a cap or a backoff can ask for hours) is not slept: the act prints
`error: paced: next act on <site> allowed in 3412s (cap 400 per 1h); not waiting` (or `(backoff after HTTP
429/503)`) and exits 1 at once, having sent nothing and used no budget. Work on another site meanwhile, or tell the
user when this one can be used again; running the act sooner only prints the same error.
Any other error status (4xx/5xx) is printed as `HTTP 404` etc. after the url line; the act itself succeeded.
A page Chrome shows again from its cache (often after `back`) sent nothing to the site: it holds nothing, and an
error status there prints as `HTTP 429 (from Chrome's cache; nothing was sent)`.
If a click/press/back leads to a page that could not be reached at all (refused, DNS, bad port), the url line shows
the URL it tried and `load failed: ERR_…` follows; the page is Chrome's error page.

| exit | meaning | what you do |
|---|---|---|
| 0 | ok | continue |
| 1 | the action failed (`error: …`) | read the reason, see "When stuck" |
| 2 | usage error (bad arguments, unknown key, text that can't be typed) | fix the command |
| 3 | challenge / block page (captcha, "Just a moment...", "Access denied"), `error: page not responding (JS dialog open, or page hung)`, or a page that asks "Leave site?" | **stop and ask the user** (below) |

Every act command (`open click hover drag type select press scroll upload back forward`) ends with `url=<url> title=<title>`. Extra lines when relevant:
`new tab: <url>` (a link opened a new tab; abx switched to it — later commands act there; this line can also
appear at the start of any command when a page opened a tab late, e.g. while an earlier `wait` or `snapshot` ran),
`closed tab: <url>` (the tab you were in closed itself, as a seat, date or sign-in picker does once you pick, or the user
closed it; you are back in the tab that opened it, and the act's `url=` line is that tab; this line can also appear at
the start of any command when the tab closed after the last one), `settle: timeout` (the page kept changing for
10 s, 20 s for `open` — normal for pages with tickers/clocks/ads; snapshot anyway and check), `settle: cycling text (…)` (abx stopped
waiting because the page only repeated text it had already shown — a carousel, a loading animation, or a pause in
loading on a page with a carousel; after a click whose script navigates late, the `url=` line can still show the
page you clicked from; if the page or content you expected is not there, `abx wait --text "<expected>"` or snapshot again),
`screenshot: <path>`
(saved on errors; look at it), `dialog: <alert|confirm|prompt|beforeunload> "<text>" -> dismissed|accepted`, on a dismissed
confirm/prompt followed by ` (to answer OK instead, rerun with --dialog accept)` (see JS dialogs below), `site notes: <path>` (this repo has notes for the host you just landed on — read
that file before going on; said once per host until abx opens a new window),
`download: <file> (completed)` before the url line (the click or `open` made Chrome save a file, a statement, invoice
or ticket, and the tab stays on its page: tell the user it is in the agent Chrome's download folder, `~/Downloads`
unless they changed it, under that name or with ` (1)` added if the folder already has one. Don't repeat the act:
each repeat saves another copy. `(canceled)`: nothing was saved; `(inProgress)`: not finished after 15 s — tell
the user to check the download in the agent window). A link that downloads through a new tab
saves the file with no `download:` line and the same `url=`: don't click it again; ask the user to check their
downloads. `url=? (page still loading; run
snapshot)` replaces the url line when the page was still loading after the action (a site that takes over 15 s to
answer makes the act take that long too; after a click that opened a new tab, the act does not wait for that tab's
page, and `new tab:` names the URL it is loading, or `?` when Chrome does not show that URL, as for a tab a page
script opened) — the action itself happened; don't repeat it, just snapshot.

## Commands

Observe (never paced):

- `abx snapshot [--all] [--max N] [--find TEXT]` — outline of the page. After `ok` (and any `new tab:` or `closed tab:` line) comes `<url> · <title>`, then one line per element:
  `- <role> "<name>" [eN]`, links add `-> <url>`. Indentation = nesting (e.g. options inside a listbox).
  A field's current value and its states come between name and ref: `- textbox "Date" = "12/07/2026" [e17]`,
  `- checkbox "Twilight" (checked) [e31]`, `- button "Book now" (disabled) [e40]`. States: `checked`, `mixed`,
  `selected`, `pressed`, `expanded`, `disabled`, `readonly`, `required`, `invalid`, `focused` — only those that are
  set (an unticked box shows none, or only `invalid` if it is required; a closed tree item shows none: one with no
  state may still open). A column or row header the page marks sorted (`aria-sort`) adds `sorted ascending`,
  `sorted descending` or `sorted other` after them, on the first line listed inside the header, usually its sort
  button (`- button "Points" (sorted descending) [e27]`), or on the header's own line with `--all`. A header
  with no sort state is unsorted, or the page does not mark it; headers inside an iframe never show one.
  Use this to verify what `type` left in a field, whether a click ticked a box or menu option, opened a section,
  or sorted a column.
  A grid or table that gives its row count (`aria-rowcount`) gets a line of its own, also without `--all`, with the
  rows it has drawn and its total after its states: `- grid "Players" (rows 1-30 of 500) [e12]`. A long grid may
  draw only the rows in view, so its other rows are in neither `snapshot` nor `text`. After a scroll it may show
  `(rows 1, 64-92 of 500)`: its header row and the rows now in view. `of unknown` means the page does not know the
  total, and `(500 rows)` alone means its rows carry no row numbers. Grids inside an iframe never show a range.
  A submit that prints `ok` with the same `url=` may have been refused by the browser's own form check (its "Please
  fill out this field" bubble is in neither `snapshot` nor `text`): look for `(invalid)` fields and empty `(required)`
  ones, fix them, and submit again. `(invalid)` shows before any submit too (a bad email, an unticked required box),
  so it is no sign that a click did anything.
  Passwords show as `•••`; values over 100 chars are cut with `…`.
  Shows interactive elements (link, button, textbox, searchbox, combobox, checkbox, radio, menuitem,
  menuitemcheckbox, menuitemradio, tab, option, listbox, switch, slider, spinbutton, gridcell, treeitem,
  DisclosureTriangle), headings and text. A rich-text editor (a comment box, a CMS body, one inside an iframe) is a
  `textbox` line even when the page gives it no role, often with an empty name: `- textbox "" [e41]`; type into
  that ref. A date picker's days are `gridcell` lines (`- gridcell "8" (disabled) [e12]`);
  a `<details>` section's summary is a `DisclosureTriangle` line, `(expanded)` once open. Text inside an element that
  its name does not say is listed under it, e.g. a link named by its aria-label: `- link "View details" [e5]`, then
  `  - StaticText "$45 · 2:30 PM · 4 spots" [e6]`. `--all` also shows named containers (navigation, regions, table
  cells…). Output is capped at 12000 chars (`--max` to change); a final `… truncated` line says so.
  A modal dialog on screen is listed first, right after the `<url> · <title>` line, followed by a
  `--- (dialog open: the rest of the page is behind it) ---` line and then the page: deal with the dialog (e.g. its
  close button) before clicking things behind it, which are covered. A drawer marked modal but closed off-screen,
  and non-modal dialogs (a chat box), stay where they are in the page.
  Elements hidden from people (display:none) are not listed. Content inside iframes (embedded booking/payment
  widgets), and in a page an `<object>` or `<embed>` shows, is listed under an `- iframe "<name>" -> <url>` line, one
  level deeper, with refs like `[f2e5]`; use them exactly like `eN` refs (`abx click f2e5`, `abx type f2e7 "text"`,
  `hover`, `select`). Captcha frames are never listed: they give the `challenge:` hand-off (exit 3).
  `--find "<text>"` prints only elements whose role, name or value contains the text (any case), each under its parent
  lines, with the same refs — use it on long pages instead of raising `--max` (e.g. `abx snapshot --find "close"`).
- `abx text [--max N]` — the visible text of the page (default cap 20000 chars). Good for reading results/tables.
  Text inside web components (open shadow roots) comes after the page's own text; each iframe the snapshot lists
  follows under its `- iframe "<name>" -> <url>` line.
- `abx screenshot [path]` — PNG of the viewport only (not the whole page); prints the path (default `~/.abx/shots/<time>.png`). Look at it
  with your image-reading tool when the outline is unclear. Image pixels = CSS pixels, so a point you read off the
  image can be used directly with `abx click <x>,<y>`.
- `abx tabs` — this agent's tabs, one line each (`- <url> · <title>`), each indented under the tab that opened it.
  The tab you are in ends in `(current)`; the tab one level up opened it, and so on back to the window's own tab:
  ```
  ok
  - https://example.com/results · Results
    - https://example.com/item/7 · Item 7
      - https://example.com/item/7/photos · Photos (current)
  ```
  In a tab with no previous page, `back` closes it and you continue in the tab it is indented under (here two such
  `back`s lead from Photos to Results; a tab's own earlier pages each take a `back` first). abx has no other way to
  switch tabs. A tab that one of those tabs opened by itself, without abx switching to it, is listed under it too;
  `back` never lands there. Tabs the user opened and other agents' windows are not listed.
- `abx wait --text "<substring>" [--timeout S]` — wait until the page text contains the substring (default 15 s).
  Any run of whitespace matches one space (a line break, a no-break space, the gap between table cells), so text
  copied from `snapshot` or `text` is found.
  It looks inside web components and every iframe the snapshot would list, including one that loads late, and keeps
  waiting while a slow site's page is still on its way. `error: timeout …` (exit 1) if it never appears.
- `abx wait --gone "<substring>" [--timeout S]` — wait until neither the page nor those iframes show the substring
  any more, matched as `--text` matches it: a "Searching…" or "Loading…" overlay has gone. On a timeout the error
  names it: `error: timeout: "Searching…" still on the page after 15 s` (exit 1).
- `abx wait --url "<substring>" [--timeout S]` — wait until the tab's url, as `url=` prints it, contains the
  substring, also when a script changes only the address (a sort or a filter). On a timeout the error names the url
  the tab still has (exit 1).
- `abx wait --ref <eN> --state <state> [--timeout S]` — wait until that element is in the state, as `snapshot`
  reads it: `enabled`, `disabled`, `expanded`, `collapsed`, `checked` or `unchecked`. Use it for a "Continue" button
  that stays `(disabled)` for a while, or a section that expands a moment after its click. `enabled` means its line
  no longer says `disabled`. `collapsed` and `unchecked` hold only for an element the page marks as able to expand
  or be checked, so a plain button is never either. `abx wait --ref <eN> --value "<substring>"` waits until a field's
  value (the `= "…"` part of its line) contains the substring, matched as `--text` matches it. The ref is refused as
  an act refuses it (`error: stale ref, run snapshot`), also when the page loads another document during the wait.
  On a timeout the error names the state the element is in (exit 1):
  `error: timeout: e12 not enabled after 15 s; now: button "Continue" (disabled)`, or `now: hidden` while the page
  hides it. `wait` takes exactly one of `--text`, `--gone`, `--url`, `--state` and `--value`; `--state` and
  `--value` need `--ref`.

Act (paced per site; the pointer moves like a hand, so each takes a moment):

- `abx open <url>` — navigate this agent's tab and wait for the page to finish loading (up to 20 s; a site that has
  not answered in 30 s gives `error: the page is still loading …`, exit 1, see Errors below). The URL needs
  its scheme (`https://example.com/`, not `example.com`); without it `open` is a usage error (exit 2). A URL Chrome
  saves as a file instead of showing it prints `download: <file> (completed)`, exit 0, and the tab keeps its page.
- `abx click <eN>` — click an element from the latest snapshot (a `StaticText` line too, e.g. a label's text). Scrolls it into view with the mouse wheel if needed
  (about 1 s per screenful — for a target many screens away, `abx scroll` there first), and swipes a strip that
  scrolls sideways (dates, time slots, cards, a wide table) to an item scrolled out of it. A carousel that snaps
  slide by slide may not move for that swipe: if an item in one stays `(off-screen)`, use its next/previous buttons.
  A `click` on a native range input, one kind of `slider` line, presses its thumb: the slider takes focus and keeps
  its value.
  Refuses elements a person couldn't click: `error: not clickable (hidden)`, `(covered by <tag>)`,
  `(covered by <role> "<name>" (close: eN))` (the overlay as the snapshot names it, and its close button), `(off-screen)`,
  `(covered by dialog "<name>")` (an open modal dialog blocks the rest of the page), `(inert)`, `(disabled)` (a
  disabled button or field takes no click until the page enables it, often once the form is complete: look for an
  empty `(required)` or an `(invalid)` field rather than retrying; `abx wait --ref eN --state enabled` waits for the
  page to enable it);
  `(transformed iframe)` for content in a scaled or rotated iframe — click it by point from a screenshot instead;
  `(scrolled out of its container)` when a box around it that clips and does not scroll shows none of it (a
  carousel that moves only by its arrows, a collapsed panel): use that box's own arrows or open the panel, then
  `snapshot` again. An element partly shown (a title cut off with "…", the last card of a strip) is clicked on the
  part you can see.
  `abx click <x>,<y>` clicks a viewport point (CSS px) — only for things the outline can't name (e.g. a canvas),
  located from a screenshot. Points outside the visible page are refused.
- `abx hover <eN>` — move the pointer onto an element (same path and checks as `click`, but a disabled one is
  hovered) and leave it there, no click. For menus that open on mouseover: `hover` the menu, `snapshot` again to see
  its items, then `click` one.
  Any other pointer command (click elsewhere, scroll) moves the pointer away and the menu may close.
- `abx drag <eN> --to <eM>` or `abx drag <eN> --by <dx> <dy>` — press the element (same path and checks as
  `click`), move the pointer with the button held, and release it over `eM`, or `dx` px right and `dy` px down from
  where it pressed (negative numbers go left and up: `--by -200 0`). Use `--to` to reorder a list or a board you
  rearrange by dragging (`abx drag <Task 3 ref> --to <Task 1 ref>`), and `--by` to pan a map or move a slider thumb
  that takes no keys (see Sliders). `ok` means the drag was sent: `abx snapshot` to see what the page did with it.
  The drop point must be on screen: when it is not, abx presses nothing and says
  `error: drag: the drop point <x>,<y> is outside the viewport (<w>x<h>)` (`--by`), or
  `error: drag: the drop target eM is not clickable (off-screen)` when no part of `eM` shows in the viewport and in
  every box that clips it, such as a list that scrolls (`--to`). Scroll so both elements show (`--to`), or drag a
  shorter distance (`--by`). A drop target that a banner or a dialog covers is refused the same way, before the
  press, with `not clickable (covered by …)`. When the cover leaves part of `eM` showing, abx releases over that
  part. A list that uses the browser's own drag-and-drop (`draggable`) is refused before anything is sent:
  `error: drag: this page uses HTML5 drag-and-drop, which abx does not drive`; say so in your report.
  `error: drag: Chrome took the drag over as its own …` means the press was on a link, an image or selected text,
  which Chrome drags itself, so the page saw no release: drag from text or a part of the item outside the link.
- `abx type <eN> "<text>" [--clear] [--settle]` — click the field (not a `StaticText` ref: `error: not clickable (not an element)`; use the textbox ref), then type the text key by key.
  A control that takes no text is refused before anything is clicked: `error: cannot type into e8 (button)`,
  `(disabled input)`, `(read-only input)`, `(checkbox)`, `(link)`, `(select)` (use `abx select`),
  `(date or time field shows no part)` (see Date fields). A `(button)` or
  `(link)` that opens a field, such as a search icon: `click` it, `snapshot`, then type into the textbox ref.
  If the click leaves focus where text cannot go, nothing is typed but the ref was clicked: `error: nothing typed
  (focus is on body)` or `(focus is on button)` — the ref was not the field; `snapshot` (the click may have opened or
  changed something) and type into the textbox ref. `(focus is on a part of the field that takes no text)`: the click
  put the caret in a part of an editor that takes no text, such as a mention chip, and the keys inserted nothing; run
  the same `type` once more (each click lands at a new random point in the field). If it refuses again, stop and
  report it: the chip may cover every point `type` clicks in this field, and then every `type` there refuses. The
  text goes at the end of
  what the field already holds (`type` appends, also after `abx press Enter` in a multi-line field); `--clear` first
  selects all and deletes the existing content (replaces) — use it for a date field. Printable text can be typed, including accents, CJK, single emoji and
  full-width/no-break spaces (`"José Ñoño 東京"`). A usage error (exit 2, nothing typed, the character is named):
  tabs, newlines and other control characters — use `abx press Tab`/`Enter` — and invisible format characters:
  zero-width joiners (joined emoji such as 👨‍👩‍👧 or 🏳️‍🌈), direction marks (U+200E/U+200F, often in text copied
  from right-to-left pages) and soft hyphens (U+00AD). Remove them from the text first.
  Typing does not submit: follow with `abx press Enter` or click the submit button.
  `--settle` waits for the page to settle after the last key, as `press` does (1.5 s or more, at most 10 s), so the
  next `snapshot` shows what the page lists or says a moment after typing: suggestions, a validation message.
- `abx select <eN> "<option>"` — choose an option of a native `<select>` dropdown (a `combobox` in the snapshot,
  with its `option` lines indented under it) by the option's text as the snapshot shows it (case doesn't matter).
  Prints `selected: "<option>"`. Any other `combobox`, such as a suggestion box or a dropdown the page builds, gets
  `error: cannot select (not a <select>)` before anything is clicked: see Suggestion boxes and custom dropdowns.
  Works like a keyboard user: clicks the dropdown, types the option's text until it is selected, clicks again to close
  the menu; when typing lands on a look-alike (`11` stops at `10`), it waits a second and presses the first letter
  again until the option is selected. Don't `click` the option lines (they are refused as hidden). On the way it passes
  through other options (those with the same first letters, sometimes an empty "Choose…" placeholder), and each one
  fires the page's change handler; if a page reacts to every change (e.g. clears or reloads), pick the option, then
  `snapshot` to check. If one navigates, you get `error: the page changed while selecting (now <url>)`; if one
  re-draws the dropdown, `error: the page replaced the dropdown while selecting`: `snapshot`, then decide whether to
  try again. When the page navigates on the first letters, which can select only the option you asked for (often a
  jump menu choosing it), abx can't read the dropdown back: you get `not read back: the page changed after typing
  "<keys>", which can select only "<option>" here` and the `url=` of the new page; `snapshot` to check it is the page
  you wanted. `error: no option '<x>' (options: …)` lists what is there; a disabled or hidden
  option (also one hidden by CSS, or in a disabled fieldset) is refused. So is an option whose text is empty or
  starts with a non-ASCII character (`error: cannot select … by typing`), before anything is clicked; an option
  sharing its typeable start with others may still not be reached (`error: could not select …`). Say so in your report.
- `abx press <key>` — `Enter Tab Escape Backspace Delete ArrowUp ArrowDown ArrowLeft ArrowRight PageUp PageDown Home
  End Space`, or one printable character (`/`, `?`, `k`), optionally with modifiers: `Shift+Tab`, `Meta+ArrowUp`,
  `Meta+k`, `Control+Shift+T`, `Alt+…`. Goes to the focused element, or to the page when nothing has focus, so a
  site's own shortcuts work: `/` to focus its search, `Meta+k` to open a command palette, `Delete` to remove a
  selected row, `Meta+b` to bold a selected word. A character that needs Shift (`?`, `K`) is pressed with Shift, as
  `type` types it. After `Meta`, `Control` or `Alt` a letter names its key (`Meta+K` is Cmd+K); add `Shift+` for
  Shift. A chord with `Meta`, `Control` or `Alt` types no text. The browser's own shortcuts are refused, exit 2 and
  nothing sent (`error: … is a browser shortcut; abx does not send it`): `Meta+T`, `Meta+W`, `Meta+L`, `Meta+N`,
  `Meta+Q`, `Meta+R`, `Meta+Shift+T`, `Meta+,`. Any other key name is `unknown key`, also exit 2,
  and so is a modifier on a character with no key, such as `Meta+漢`.
  Chords act as on a Mac: `Meta+ArrowUp`/`Meta+ArrowDown` go to the top/bottom of the page (of the text in a field),
  `Meta+ArrowLeft`/`Meta+ArrowRight` to the start/end of the line, `Alt+ArrowLeft`/`Alt+ArrowRight` one word,
  `Meta+Backspace` deletes to the line start; `Meta+Enter` is the usual "send" shortcut of chat and comment boxes.
  `Home`/`End` scroll the page as on a Mac, even in a field, and move the caret only when nothing scrolls; in a field
  use the Meta chords above (with `Shift+` to select). On a focused `slider`, `Home`, `End`, `PageUp`, `PageDown` and
  the arrows move the slider (see Sliders).
- `abx scroll <down|up> [px]` — wheel-scroll the page (default 600 px), e.g. `abx scroll down 20000` to reach the
  bottom of a long page quickly. Right after `abx hover <ref>` on an item of a list or pane that scrolls on its own,
  it wheels over that item instead, scrolling that list or pane, until the pointer moves (`click`, `type`, `select`)
  or the page changes. If a number field inside that pane has focus, or the item is inside an iframe, it wheels
  mid-page as usual. Not needed for targets a few screens away — `click` scrolls by itself.
- `abx back` — previous page in this tab. While a page is still on its way (`url=?`, or `error: the page is still
  loading`), the page a click or `open` was loading is not in the tab's history yet: `back` goes to the page before
  the one you were on. After a `back` still on its way, the next `back` goes one page further back. Its `url=` line
  names the page; it takes about 30 s there. In a tab a link opened (after `new tab:`) with no previous page left, it
  closes that tab, as a person would with Cmd+W, and you are back in the tab that opened it: `closed tab: <url>`, then
  `url=` of that tab. Use it to return to a results list that opens each result in a new tab; if that fails, `open`
  the list URL again — the one page you may `open` that the user did not give you. `abx tabs` shows the tabs `back`
  goes up through. A page you typed into may ask "Leave site?" instead (or a page may be slow to close): `back` then
  exits 3 and the tab stays open; hand it to the user (they choose, it is their data), do not retry. If the tab
  closes after all, your next command continues in the tab that opened it and starts with `closed tab: <url>`.
- `abx forward` — next page in this tab: the page a `back` left, as Cmd+] goes forward. Its `url=` line names the
  page. With no next page it exits 1 `error: no next page in this tab` and sends nothing. A "Leave site?" it
  raises is handed to the user, as with `back` (see JS dialogs below).
- `abx upload <eN> <file> [<file>...]` — choose files for an upload: clicks the ref the way `click` does and answers
  the file dialog with the files (no dialog appears). The ref is the file input itself (listed as a `button` with the
  input's label and its value, e.g. `- button "Resume" = "No file chosen" [e9]`) or the button/label the page uses to open it ("Choose file",
  "Upload"). Prints `uploaded: <names>`. Errors: `no file chooser opened` (that ref doesn't open one — try the
  other candidate), `this input takes one file`, `this input takes a folder` (folder pickers are not
  supported, nor are refs inside a cross-site iframe). A missing file is a usage error (exit 2). Drag-and-drop-only drop
  zones are not supported. Uploading is usually a step toward submitting — the autonomy rule below applies.

**JS dialogs** (alert / confirm / prompt / "Leave site?"): when an act opens one, abx closes it after a short pause
and prints `dialog: confirm "Delete this item?" -> dismissed`. By default it answers **Cancel** (an alert just closes;
a prompt returns nothing). To answer **OK** instead, repeat the same act with `--dialog accept` (any act command takes
it; a prompt gets its pre-filled text). Read the dialog text first: OK on "Delete …?", "Confirm purchase?" and the like
is a commit — ask the user (Rules, Autonomy).
A **"Leave site?"** (the page holds unsaved changes, often what you typed) that `back`, `forward`, `open`, a click or
a key raises is answered Cancel too, so you stay on the page, and the act exits 3: `error: this page asks before leaving
("Leave site?") and abx stayed on it — ask the user whether to leave …`. Leaving drops those changes: ask the user,
and only if they say leave, repeat the act with `--dialog accept`. (When `back` would close the tab, the dialog stays
up in the window for the user to answer instead; see `back`.)
A dialog that a page in a **new tab** shows while it loads (e.g. a link that opens a tab which alerts at once) is not
closed: you get `page not responding` (exit 3) — hand off as below. So does a page that asks again every time it is
answered (about 30 s of `dialog:` lines, then exit 3 with the last dialog still open).

Errors you will see: `error: stale ref, run snapshot` (a new page loaded since your snapshot — take a new one),
`error: no previous page in this tab` (the agent's own window, or a tab whose opener is gone; `back` never closes
these), `error: navigation failed: net::ERR_…`, `error: this tab closed and no tab that opened it is open; …`
(your next command starts in a new, blank agent window), `error: the tab closed before <command> finished: …` with
`closed tab: <url>` (the tab closed while abx was still typing, moving the pointer or clicking — you are in the tab that
opened it; part of the action may not have happened: snapshot and check before going on), `error: this tab closed; …`
(it closed while abx was reading it, e.g. during `wait` or `snapshot`, or after an act sent its action: the action may
have happened, so snapshot to check before you repeat it; your next command starts with `closed tab: <url>` in the tab
that opened it),
`error: the tab crashed ("Aw, Snap!") — run abx open <url> to load the page again` (a heavy page can crash the tab;
`abx open` the URL from your last `url=` line, then snapshot; `abx back` works there too and goes to the page before
it. In a crashed tab each command takes about 15 s.),
`error: the page is still loading (the site has not answered yet) — run abx snapshot in a moment` (a slow site: an
`open` it got no answer from in 30 s, or a command while a page is still on its way; the page still comes. Don't
repeat an act; snapshot, or `abx wait --text "<expected>"`, in a moment. If it still says so after a minute or two,
the site is not answering: `abx open` the URL from your last `url=` line to leave it, and tell the user.)
`snapshot` and `text` say `error: the page is still loading, or the link that opened this tab led to no page — …`
when the tab has no page to read: its page is on its way, as above, or the link that opened the tab got no page (a
link answered with 204 No Content). Snapshot again in a moment; if it still says so in a tab a link opened, `abx back`
closes that tab.

## Rules

- **Autonomy.** Browse, search, read, fill search forms and pick dates freely. **Ask the user before anything that
  commits**: book, reserve, buy, pay, add to cart, send, post, submit an application, delete, or change an account
  (password, email, settings). Never enter personal data or create accounts unless the user told you to.
- **Only through abx.** Never use curl, WebFetch, `fetch()`, wget or any HTTP client against the site you are
  browsing — it looks like a bot and can get the user's real account blocked. Reading unrelated docs is fine.
- **Click links, don't `open` them.** Navigate by clicking what the page shows; `open` only a URL the user gave you, or a
  list page `back` could not return to (each `open` looks like a typed URL with no `Referer`). Don't guess URLs.
- **Don't repeat identical queries.** If a search or click didn't give what you wanted, change something
  (different words, different element) instead of re-running the same command.
- **Never touch hidden elements.** If abx says `not clickable (hidden)` or `(off-screen)`, the page may just have
  changed (menu closed, list re-rendered): take a fresh `snapshot` and retry once with the new ref. If it is still
  hidden/off-screen, treat it as a trap for bots — don't reach it another way (coordinates, keyboard, scrolling
  tricks); look for the visible control that does the same thing.
- **Exit 3 = stop.** On a challenge (captcha, "checking your browser", access denied): stop, and tell the user
  exactly what the output says — e.g. `Please solve the check in the "main" Chrome window, then tell me to
  continue.` Wait for their reply, then `abx snapshot` and carry on. Never try to solve or bypass it yourself.
  Same for `page not responding (JS dialog open, or page hung)`: usually the page showed an alert/confirm box on its
  own, between commands, or a new tab showed one while loading — abx closes only dialogs its own act opened in the
  current tab (every command times out until it is closed).
  Ask the user to close it in the agent window, then `abx snapshot` — the click before it did happen; don't repeat it.
- **When stuck:** retry the same step once (after a fresh `snapshot`). Then try at most 3 *different* strategies
  (e.g. a different element, `wait --text` then snapshot, `text` or `screenshot` to understand the page, keyboard:
  click the field then `press Tab`/`ArrowDown`/`Enter`). Still stuck → stop and report what you tried and what you
  saw (include the last screenshot path).
- If the user moves their own mouse over the agent window, the pointer may appear to jump. Harmless.

## Recurring checks (watching a site on a schedule)

Runs at the same minute every hour, and polling all night, are bot signals on their own. When you run, or set up,
a repeated check of a site:

- **Jitter the start.** Never a fixed clock minute (`:00`, `:30`) or an exact interval. Vary each gap by several
  minutes (e.g. 30 min ± 10). In Claude Code, prefer `/loop` with no interval so you pick each delay yourself;
  with a cron-style scheduler, use odd minutes and change them now and then. Never `/schedule`: it starts a cloud
  agent, which cannot reach the agent Chrome on the user's machine.
- **No more often than every 15–30 minutes** per site, and one pass per run: open, read what you need, stop.
- **Back off when nothing changes.** After each run with no news, lengthen the next gap (e.g. ×1.5, up to about
  2 hours); go back to the base interval only when something changed or the user asks. If the user named an
  interval ("every 30 minutes"), keep it (jittered) instead of backing off; the overnight pause still applies.
- **Pause overnight** (roughly 23:00–07:00 the user's local time) unless the user asked for overnight checks.
- **Stop when the goal is met** (the slot appeared, the price dropped) or the deadline passed, and tell the user.

## Several agents at once

Each agent needs its own window: set `ABX_AGENT=<name>` on every command (e.g. `ABX_AGENT=golf abx snapshot`).
Use **one agent per site/domain** — agents on the same site share its pacing (they take turns, so both slow down)
and look like one busy user.
Commands for the same agent name are serialised automatically. Default name: `main`.

## Site notes

Notes live in `skills/browser/sites/<host>.md` in this repo (the `sites/` folder next to this file), one file per
host, where `<host>` is the URL's host name without a leading `www.` — e.g. `https://www.baylandsgolflinks.com/x`
→ `sites/baylandsgolflinks.com.md`, `https://baylandsbw.ezlinksgolf.com/search` → `sites/baylandsbw.ezlinksgolf.com.md`.
Before working on a site, read the file for each host you visit, if it exists (reading these is always allowed);
an act that lands on a host with a notes file prints `site notes: <path>` the first time, as a reminder.
After the task, append to (or create) one file per host the task touched: where the useful links are, which widgets
need `wait --text`, quirks, what failed. Keep it short and factual.

## Configuration (environment)

`ABX_PROFILE_NAME=<name>` or `abx --profile <name> …` (a Chrome profile the user set up in `~/.abx/profiles.json`;
use one only when the user names it; sets profile dir, port and the default agent name) · `ABX_AGENT` (window name,
default `main` or the profile name) · `ABX_PORT` (9222) · `ABX_PROFILE` (`~/.agent-chrome`) · `ABX_HOME`
(`~/.abx`: agent state, pacing, logs in `runs/<date>/actions.jsonl`, error screenshots) · `ABX_PACE=0` disables
pacing (tests only; pacing is always off for localhost) · `ABX_MAX_WAIT` (540: the longest pacing wait, in seconds,
an act sleeps; a longer one is refused as above — if your command timeout is under 10 min, set it a minute below
that). The user may change the per-site budgets in
`~/.abx/pacing.json` under `"caps"` (e.g. `{"*": {"1h": 300}, "example.com": {"24h": 500}}`; `null` turns a window
off) — don't raise them yourself.
If output line 2 is `warning: the Chrome on port N runs profile X, not Y`, you are in the wrong Chrome (wrong
logins): stop and tell the user. Never point abx at the user's everyday Chrome profile; abx refuses it.
