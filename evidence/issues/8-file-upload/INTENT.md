# #8 File upload: `abx upload <ref> <path>` — intent (coder r1)

- **Goal**: an agent can choose files for an upload form: `abx upload <eN> <file>...` makes the page's file input
  hold those files, and what the page can observe looks like a person choosing a file (a real click on the control,
  then trusted input/change), not a file appearing from nowhere.
- **Decision to make** (the issue asks): `DOM.setFileInputFiles` alone vs a trusted click with the chooser
  intercepted (`Page.setInterceptFileChooserDialog`, which may need `Page.enable`). Settle it by a spike on a
  throwaway Chrome; record it in DECISIONS.md and TELLS.md.
- **Out of scope**: drag-and-drop drop zones, file inputs in iframes, any real website, t_abx.py's existing checks,
  the agent Chrome on 9222.
- **Done when / proof**: on `stealth-check/www/upload.html` served locally, with a throwaway Chrome
  (`stealth-check/t_upload.py`, port 9339): (1) `abx upload` on a plain `<input type=file>` → the page's `change`
  handler reads the exact file name, size and contents; (2) via a styled button that calls a hidden input's
  `.click()`, two files land; (3) the page log shows a human click (>=10 moves) then trusted input/change, and the
  probe stays clean (webdriver false, no cdpNow/cdpEver, no untrusted input, no globals); (4) refusals: no chooser,
  two files into a single input, off-screen honeypot input, missing file (exit 2). Unit tests for the command flow,
  the CDP event wait, and an allowlist test that scopes `Page.enable` to `cmd_upload`.
- **Tier**: high (new CDP methods, stealth/input behaviour). Coder wrote the tests first (tests commit 552fead).
