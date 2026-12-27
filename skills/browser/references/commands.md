# Commands in full

`SKILL.md` gives one line per command. This file gives each command's details, refusals and limits.

## Observe (never paced)

### `abx snapshot [--all] [--max N] [--find TEXT]`

The outline of the page. After `ok` (and any `new tab:` or `closed tab:` line) comes `<url> · <title>`, then one
line per element: `- <role> "<name>" [eN]`; links add `-> <url>`. Indentation shows nesting (options inside a
listbox, for example).

- A field's current value and its states come between name and ref: `- textbox "Date" = "12/07/2026" [e17]`,
  `- checkbox "Twilight" (checked) [e31]`, `- button "Book now" (disabled) [e40]`. States: `checked`, `mixed`,
  `selected`, `pressed`, `expanded`, `disabled`, `readonly`, `required`, `invalid` and `focused`, only those that
  are set. An unticked box shows none, or only `invalid` if it is required. A closed tree item shows none, and one
  with no state may still open. Use the states to check what `type` left in a field, whether a click ticked a box or
  menu option, or whether it opened a section.
- Passwords show as `•••`; values over 100 characters are cut with `…`.
- It lists interactive elements (link, button, textbox, searchbox, combobox, checkbox, radio, menuitem,
  menuitemcheckbox, menuitemradio, tab, option, listbox, switch, slider, spinbutton, gridcell, treeitem,
  DisclosureTriangle), headings and text. Elements hidden from people (`display:none`) are not listed.
- A rich-text editor (a comment box, a CMS body, one inside an iframe) is a `textbox` line even when the page gives
  it no role, often with an empty name: `- textbox "" [e41]`. Type into that ref.
- A `<details>` section's summary is a `DisclosureTriangle` line, `(expanded)` once open.
- Text inside an element that its name does not say is listed under it. A link named by its aria-label:
  `- link "View details" [e5]`, then `  - StaticText "$45 · 2:30 PM · 4 spots" [e6]`.
- `--all` also shows named containers (navigation, regions, table cells and others).
- Output is capped at 12000 characters (`--max` to change); a final `… truncated` line says so. On a long page, use
  `--find "<text>"` instead of raising `--max`: it prints only elements whose role, name or value contains the text
  (any case), each under its parent lines, with the same refs (`abx snapshot --find "close"`).
- A modal dialog, iframes and grids with a row range: see `references/pages.md`.

### `abx text [--max N]` and `abx text <ref> [--max N]`

The visible text of the page (default cap 20000 characters), good for reading results and tables. Text inside web
components (open shadow roots) comes after the page's own text; each iframe the snapshot lists follows under its
`- iframe "<name>" -> <url>` line.

With a ref (`e12`, or `f2e5` in an iframe), it prints the visible text of that one element and everything inside it,
web components included, and no other text of the page. On a long page, read one part this way (a `dialog`, or a
`region` that `snapshot --all` lists) instead of raising `--max`. An iframe inside the element is not read, and an
element the page has hidden since the snapshot prints no text. If the page loaded a new document or removed the
element since the snapshot, the ref is stale.

### `abx screenshot [path]`

A PNG of the visible part of the page (the viewport). It prints the path (default `~/.abx/shots/<time>.png`). Look at it
with your image-reading tool when the outline is unclear. Image pixels are CSS pixels, so a point you read off the
image works directly with `abx click <x>,<y>`.

### `abx wait`

`wait` takes exactly one of `--text`, `--gone` and `--state`; `--state` needs `--ref`. Each takes `--timeout S`
(default 15 s) and exits 1 with `error: timeout …` when it runs out.

- `abx wait --text "<substring>"`: wait until the page text contains the substring. Any run of whitespace matches one
  space (a line break, a no-break space, the gap between table cells), so text copied from `snapshot` or `text` is
  found. It looks inside web components and every iframe the snapshot would list, including one that loads late, and
  keeps waiting while a slow site's page is still on its way.
- `abx wait --gone "<substring>"`: wait until neither the page nor those iframes show the substring, matched as
  `--text` matches it, for example until a "Searching…" overlay has gone.
- `abx wait --ref <eN> --state <state>`: wait until the element is in the state, as `snapshot` reads it: `enabled`,
  `disabled`, `expanded`, `collapsed`, `checked` or `unchecked`. Use it for a "Continue" button that stays
  `(disabled)` for a while, or a section that expands a moment after its click. `enabled` means its line no longer
  says `disabled`. `collapsed` and `unchecked` hold only for an element the page marks as able to expand or be
  checked, so a plain button is never either. The ref is refused as an act refuses it, also when the page loads
  another document during the wait. On a timeout the error names the element's state:
  `error: timeout: e12 not enabled after 15 s; now: button "Continue" (disabled)`, or `now: hidden`.

## Act (paced per site)

Every act command takes `--dialog accept` (see `references/output.md`, JS dialogs).

### `abx open <url>`

Navigate this agent's tab and wait for the page to finish loading (up to 20 s). A site that has not answered in 30 s
gives `error: the page is still loading …` (exit 1). The URL needs its scheme (`https://example.com/`, not
`example.com`); without it `open` is a usage error (exit 2). A URL Chrome saves as a file instead of showing it prints
`download: <file> (completed)`, exit 0, and the tab keeps its page.

### `abx click <eN>` and `abx click <x>,<y>`

Click an element from the latest snapshot, a `StaticText` line too (a label's text, for example). It scrolls the
element into view with the mouse wheel if needed, about 1 s per screenful: for a target many screens away, run
`abx scroll` there first. A `click` on a native range input, one kind of `slider` line, presses its thumb: the slider
takes focus and keeps its value.

It refuses elements a person couldn't click:

- `(hidden)`, `(off-screen)`, `(inert)`: see the hidden-elements rule in `SKILL.md`.
- `(covered by <tag>)`, `(covered by <role> "<name>" (close: eN))`, `(covered by dialog "<name>")`: see
  `references/pages.md`.
- `(disabled)`: a disabled button or field takes no click until the page enables it, often once the form is complete.
  Look for an empty `(required)` or an `(invalid)` field before you retry; `abx wait --ref eN --state enabled` waits
  for the page to enable it.
- `(transformed iframe)`: content in a scaled or rotated iframe. Click it by point from a screenshot.
- `(scrolled out of its container)`: see `references/pages.md`.
- `(no room for text beside its buttons)`: a field too narrow to show any text beside the buttons Chrome draws in it,
  such as a number field narrower than its arrows.

`abx click <x>,<y>` clicks a viewport point (CSS px), only for things the outline can't name (a canvas, for example),
located from a screenshot. abx refuses points outside the visible page.

### `abx hover <eN>`

Move the pointer onto an element (same path and checks as `click`, but a disabled element is hovered) and leave it
there, with no click. Any other pointer command (a click elsewhere, a scroll) moves the pointer away. For menus that
open on mouseover, see `references/pages.md`.

### `abx drag <eN> --to <eM>` and `abx drag <eN> --by <dx> <dy>`

Press the element (same path and checks as `click`), move the pointer with the button held, and release it over `eM`,
or `dx` px right and `dy` px down from where it pressed. Negative numbers go left and up: `--by -200 0`. Use `--to` to
reorder a list or a board you rearrange by dragging (`abx drag <Task 3 ref> --to <Task 1 ref>`), and `--by` to pan a
map or move a slider thumb that takes no keys. `ok` means the drag was sent: `abx snapshot` to see what the page did
with it.

- The drop point must be on screen; otherwise abx presses nothing. With `--to`, the drop target must show in the
  viewport and in every box that clips it, such as a list that scrolls. Scroll so both elements show (`--to`), or drag
  a shorter distance (`--by`).
- A drop target that a banner or a dialog covers is refused the same way, before the press. When the cover leaves
  part of `eM` showing, abx releases over that part.
- `error: drag: this page uses HTML5 drag-and-drop, which abx does not drive`: nothing was sent. Say so in your
  report.
- `error: drag: Chrome took the drag over as its own …`: the press was on a link, an image or selected text, which
  Chrome drags itself, so the page saw no release. Drag from text or a part of the item outside the link.

### `abx type <eN> "<text>" [--clear] [--settle]`

Click the field, then type the text key by key. Use the textbox ref, not a `StaticText` ref
(`error: not clickable (not an element)`).

- A control that takes no text is refused before anything is clicked: `error: cannot type into e8 (button)`,
  `(disabled input)`, `(read-only input)`, `(checkbox)`, `(link)`, `(select)` (use `abx select`), or
  `(date or time field shows no part)` (see `references/dates.md`). A `(button)` or `(link)` that opens a field,
  such as a search icon: `click` it, `snapshot`, then type into the textbox ref.
- If the click leaves focus where text cannot go, nothing is typed but the ref was clicked:
  `error: nothing typed (focus is on body)` or `(focus is on button)`. The ref was not the field: `snapshot` (the
  click may have opened or changed something) and type into the textbox ref.
- `(focus is on a part of the field that takes no text)`: the click put the caret in a part of an editor that takes
  no text, such as a mention chip. Run the same `type` once more: each click lands at a new random point in the
  field. If it refuses again, stop and report it, because the chip may cover every point `type` clicks in this field.
- The text goes at the end of what the field already holds (`type` appends, also after `abx press Enter` in a
  multi-line field). `--clear` first selects all and deletes the existing content; use it for a date field.
- Printable text can be typed, including accents, CJK, single emoji and full-width or no-break spaces
  (`"José Ñoño 東京"`). A usage error (exit 2, nothing typed, the character named): tabs, newlines and other control
  characters (use `abx press Tab` or `Enter`), and invisible format characters: zero-width joiners (joined emoji such
  as 👨‍👩‍👧 or 🏳️‍🌈), direction marks (U+200E, U+200F, often in text copied from right-to-left pages) and soft hyphens
  (U+00AD). Remove them from the text first.
- Typing does not submit: follow with `abx press Enter` or click the submit button.
- `--settle` waits after the last key until the page settles, as `press` does (1.5 s or more, at most 10 s), so the
  next `snapshot` shows what the page lists or says a moment after typing: suggestions, a validation message.

### `abx select <eN> "<option>"`

Choose an option of a native `<select>` dropdown (a `combobox` in the snapshot, with its `option` lines indented under
it) by the option's text as the snapshot shows it (case doesn't matter). It prints `selected: "<option>"`. Any other
`combobox`, such as a suggestion box or a dropdown the page builds, gets `error: cannot select (not a <select>)`
before anything is clicked: see `references/forms.md`. Don't `click` the option lines; abx refuses them as hidden.

It works like a keyboard user: it clicks the dropdown, types the option's text until it is selected, and clicks again
to close the menu. When typing lands on a look-alike (`11` stops at `10`), it waits a second and presses the first
letter again until the option is selected. On the way it passes through other options (those with the same first
letters, sometimes an empty "Choose…" placeholder), and each one fires the page's change handler.

- If a page reacts to every change (clears or reloads, for example), pick the option, then `snapshot` to check.
- `error: the page changed while selecting (now <url>)`, or `error: the page replaced the dropdown while selecting`:
  `snapshot`, then decide whether to try again.
- When the page navigates on the first letters, which can select only the option you asked for (often a jump menu
  choosing it), abx can't read the dropdown back. You get
  `not read back: the page changed after typing "<keys>", which can select only "<option>" here` and the `url=` of the
  new page: `snapshot` to check it is the page you wanted.
- `error: no option '<x>' (options: …)` lists what is there. A disabled or hidden option (also one hidden by CSS, or in
  a disabled fieldset) is refused. So is an option whose text is empty or starts with a non-ASCII character
  (`error: cannot select … by typing`), before anything is clicked. An option sharing its typeable start with others
  may still not be reached (`error: could not select …`). Say so in your report.

### `abx press <key>`

`Enter Tab Escape Backspace Delete ArrowUp ArrowDown ArrowLeft ArrowRight PageUp PageDown Home End Space`, or one
printable character (`/`, `?`, `k`), optionally with modifiers: `Shift+Tab`, `Meta+ArrowUp`, `Meta+k`,
`Control+Shift+T`, `Alt+…`. The key goes to the focused element, or to the page when nothing has focus, so a site's
own shortcuts work: `/` to focus its search, `Meta+k` to open a command palette, `Delete` to remove a selected row,
`Meta+b` to bold a selected word.

- A character that needs Shift (`?`, `K`) is pressed with Shift, as `type` types it. After `Meta`, `Control` or `Alt`
  a letter names its key (`Meta+K` is Cmd+K); add `Shift+` for Shift. A chord with `Meta`, `Control` or `Alt` types
  no text.
- The browser's own shortcuts are refused, exit 2 and nothing sent: `Meta+T`, `Meta+W`, `Meta+L`, `Meta+N`,
  `Meta+Q`, `Meta+R`, `Meta+Shift+T`, `Meta+,`. Any other key name is `unknown key`, also exit 2, and so is a
  modifier on a character with no key, such as `Meta+漢`.
- Chords act as on a Mac: `Meta+ArrowUp` and `Meta+ArrowDown` go to the top and bottom of the page (of the text in a
  field), `Meta+ArrowLeft` and `Meta+ArrowRight` to the start and end of the line, `Alt+ArrowLeft` and
  `Alt+ArrowRight` one word, and `Meta+Backspace` deletes to the line start. `Meta+Enter` is the usual "send"
  shortcut of chat and comment boxes.
- `Home` and `End` scroll the page as on a Mac, even in a field, and move the caret only when nothing scrolls. In a
  field, use the Meta chords above (with `Shift+` to select). On a focused `slider`, `Home`, `End`, `PageUp`,
  `PageDown` and the arrows move the slider (see `references/forms.md`).

### `abx scroll <down|up> [px]`

Wheel-scroll the page (default 600 px); `abx scroll down 20000` reaches the bottom of a long page quickly. Right after
`abx hover <ref>` on an item of a list or pane that scrolls on its own, it wheels over that item instead, scrolling
that list or pane, until the pointer moves (`click`, `type`, `select`) or the page changes. If a number field inside
that pane has focus, or the item is inside an iframe, it wheels mid-page as usual. Targets a few screens away need no
scroll: `click` scrolls by itself.

### `abx back`

The previous page in this tab. Its `url=` line names the page.

- While a page is still on its way (`url=?`, or `error: the page is still loading`), the page a click or `open` was
  loading is not in the tab's history yet: `back` goes to the page before the one you were on. After a `back` still on
  its way, the next `back` goes one page further back; it takes about 30 s there.
- If a `back` is still on its way after 10 s, it prints `back: still on its way to <url>; …` and a `url=` line that
  names the page you are still on: snapshot in a moment before you act.
- In a tab a link opened (after `new tab:`) with no previous page left, it closes that tab, as a person would with
  Cmd+W, and you are back in the tab that opened it: `closed tab: <url>`, then the `url=` of that tab.
- A page you typed into may ask "Leave site?" instead, or a page may be slow to close: `back` then exits 3 and the tab
  stays open (see `references/output.md`).

### `abx upload <eN> <file> [<file>...]`

Choose files for an upload: abx clicks the ref the way `click` does and answers the file dialog with the files (no
dialog appears). The ref is the file input itself, listed as a `button` with the input's label and its value
(`- button "Resume" = "No file chosen" [e9]`), or the button or label the page uses to open it ("Choose file",
"Upload"). It prints `uploaded: <names>`.

- `no file chooser opened`: that ref doesn't open one; try the other candidate.
- `this input takes one file`, `this input takes a folder`: folder pickers are not supported, nor are refs inside a
  cross-site iframe. Drop zones that take only drag-and-drop are not supported either.
- A missing file is a usage error (exit 2).

Uploading is usually a step toward submitting: the autonomy rule applies.
