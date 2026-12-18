# #164 `abx type` prints ok when the ref cannot take text

**Goal.** `abx type <ref> <text>` clicks the ref and sends keys with no check that the keys can land as text. On a
button it presses the button (and a typed space presses it again), on a disabled field the keys go to `<body>`
where page shortcuts listen, on a read-only field nothing changes; each time it prints `ok`. When this is done,
`type` never reports success for keys that went nowhere or to another element: it refuses a native control that
cannot take text before clicking it, and after the click it sends no key unless focus sits where text can go.

**Smallest change.** One page-side question asked twice, both through the already-allowlisted
`Runtime.callFunctionOn` in the isolated world, on the ref's node:
- before the act, on the ref: a native control (`input`, `textarea`, `select`, `button`, `a[href]`) that does not
  match `:read-write` is refused as `error: cannot type into <ref> (<why>)` (disabled input, read-only input,
  button, link, checkbox, select ...). Nothing is clicked. Anything else (a custom widget, a wrapper) goes on.
- after the click, before the first key (and before `--clear`'s keys): the deep `document.activeElement` in the
  ref's frame. If it is `<body>` (and not contenteditable), a native control that takes no text, or a custom
  control a key would activate (explicit ARIA role button, checkbox, link, menuitem*, radio, switch, tab), fail
  with `nothing typed (focus is on <what>)` and send no key. A focused combobox/listbox widget, a field in a shadow
  root, or an editor iframe still gets the keys (main's behaviour there). This narrows the issue's "fail unless
  editable" so the branch never refuses what main types into.
- `readonly` joins the snapshot's printed states.
Spikes in real Chrome 158 confirm `:read-write` holds for every text-like and date/time input type, textarea and
contenteditable (also a contenteditable or designMode `<body>`), and not for disabled, read-only or non-text
controls (`r1-coder/spike-read-write.txt`, `r1-coder/spike-focus.txt`, `r1-coder/spike-roles.txt`).

**Out of scope.** Refusing ARIA-role controls (`div role=button`) before the click: one may be a search icon that
focuses a field, so only the after-click check covers them (they are clicked, then refused). Closed shadow roots
(focus reads as the host, which passes). `select`, `click`, `press`, `upload`. No new CDP method, no input timing
change.

**Done when / proof.**
- Unit (`abx/tests/test_type.py`, fake CDP): a refused control raises `cannot type into e7 (<why>)` with no mouse
  press and zero `Input.dispatchKeyEvent`; focus left on body or a checkbox after the click raises
  `nothing typed (focus is on <what>)` after exactly one press, with zero key events, `--clear` included; a normal
  field still gets every character. `abx/tests/test_snapshot.py`: a readonly textbox prints `(readonly)`. Red on
  main, green on the branch.
- Integration (`stealth-check/t_abx.py`, `www/index.html`, throwaway Chrome on 9335): `abx type` on the "Click me"
  button, a disabled field and a read-only field each exit 1 with the reason; the page sees no click on them and
  no key; the read-only field keeps `fixed`; the snapshot marks it `(readonly)`. A `span role=button` (not
  focusable) is clicked once, then `nothing typed (focus is on body)`, no keys; a `div role=button tabindex=0` is
  clicked once, then `nothing typed (focus is on button)`, no keys. The existing type checks (8-13,
  43, 85 frames) still pass. Main fails the new checks.

**Tier.** standard: two modules (`page.py` JS + `STATES`, `cli.py` `cmd_type`), act behaviour (fewer inputs, never
more), no new CDP method, no stealth change.
