# #286: a contenteditable editor with no ARIA role gets a textbox line

**Goal.** An editing host Chrome gives no control role (a bare `<div contenteditable>`, Quill's `.ql-editor`, the
`<body contenteditable>` of a TinyMCE / CKEditor 4 iframe) gets a `- textbox "<name>" [ref]` line in the default
`abx snapshot`, with what it holds as the value, so an agent can `abx type <ref> "…"` into it like any other field.

**Out of scope.** Editors that already carry a role (role=textbox, CKEditor 5, Lexical, Slate; #228, #170); how `type`
moves the caret inside a multi-paragraph editor; any new CDP method (none needed: the AX tree already says
`editable` and `focusable`); real editor libraries or real sites.

**Done when / proof.**
- stealth-check/www/fields.html gains a role-less contenteditable div (holding text), an empty Quill-shaped editor and
  an iframe whose `<body contenteditable aria-label="Rich Text Area">` is the editor; the default snapshot lists each
  as `textbox` (frame ref for the iframe one).
- `abx type <that ref> "hello"` exits 0 and the next snapshot shows the text as that line's value
  (new t_abx.py checks, lane A integration run).
- A unit case in abx/tests/test_snapshot.py over a real Chrome capture of that page covers it; the existing fixture
  tests and their rendered outputs (ax_fields/ax_roles/ax_dates) are unchanged (render diff main vs branch).

**Tier.** small: one function in one module (`format_snapshot.walk`), easy to undo, no new CDP method, the type path
is untouched.
