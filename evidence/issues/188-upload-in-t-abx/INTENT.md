# #188: `abx upload` checked by the gated integration run; t_upload.py removed

**Goal.** `stealth-check/t_abx.py`, the integration run the workflow gates on, exercises `abx upload` end to end on
`upload.html`. A change to the shared click guard (`STYLE_JS`/`COVER_JS` `fileOk`) that breaks upload then fails
the gate. Today only `stealth-check/t_upload.py` does this, and no workflow step runs it. It is a second copy of the
harness (runner, `check()`, probe reader, ref regex, front-app reader, server start) that has drifted: no SUMMARY line,
INFO instead of NOT-EXERCISED on a locked screen.

**Smallest change.** Move t_upload.py's cases into t_abx.py as `check_upload()` on t_abx's own helpers (`abx`,
`check`, `ref`, `page_line`, `wait_for`), then delete t_upload.py and its README line. Fold in #161 (still open): the
three iframe upload cases that today live only in evidence scripts (same-origin frame filled; cross-site frame and a
same-site frame nested in it refused before any click), as two pages under `stealth-check/www/`.

**Out of scope.** abx itself (`abx/abx/*.py` unchanged, no new CDP method). Putting the upload pages under the
probe-wide checks (the button flow's page calls `input.click()` itself, an untrusted click the probe flags; that needs
a ruling on an existing check line, so it is proposed as a follow-up). The other side scripts in `stealth-check/`.

**Done when / proof.**
- Tests first: a unit test that every `abx` subcommand is run by t_abx.py. Red on main (upload is missing), `r1-coder/red.txt`.
- A t_abx.py run on the branch prints the upload checks, each PASS or NOT-EXERCISED with a reason (`r1-coder/integration.txt`).
- `stealth-check/t_upload.py` is gone; README, TELLS C18 and test docstrings point at t_abx.py.
- Breaking the `fileOk` branch of COVER_JS in a scratch tree makes t_abx.py fail on the upload checks
  (`r1-coder/mutation-cover-fileok.txt`).
- Unit suite green (`r1-coder/unit.txt`); tests-untouched diff after the tests commit (`r1-coder/tests-untouched.txt`).

**Tier.** Small: test harness and fixture pages only, easy to undo.
