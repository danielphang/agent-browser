# Issue #11 — close JS dialogs (alert/confirm/prompt) instead of handing off

**Goal.** When an abx action (click, type, press, open, back, scroll) makes the page open a JS dialog, abx closes it
itself — dismiss by default, accept with `--dialog accept` — after a human-like pause, and reports the dialog's type and
text (`dialog: confirm "…" -> dismissed`). Today every such command hangs 15 s and exits 3 asking the user to close it.

**Evaluation the issue asked for (spike, Chrome 158, throwaway profile, local page):**
- `Page.handleJavaScriptDialog` without `Page.enable` → `No dialog is showing` (`r1-coder/spike1-new-session.txt`).
- `Page.enable` sent after the dialog opened times out (renderer blocked), and the dialog still cannot be closed from
  that session. A dialog is only closable from a session that had `Page.enable` on *before* it opened, and closing that
  session leaves the dialog hanging (`r1-coder/spike2-enable-first.txt`, last block).
- With `Page.enable` first, `Page.javascriptDialogOpening` gives type/message/defaultPrompt and
  `Page.handleJavaScriptDialog` closes alert/confirm/prompt with the chosen answer (`spike2-enable-first.txt`).
- Consequence: a separate `abx dialog accept|dismiss` command (a new process, new session) **cannot** close a dialog.
  The decision has to be made in the command that triggered it, so the interface is a per-command `--dialog
  accept|dismiss` flag instead. Recorded in DECISIONS.md as a deviation from the issue text.

**Out of scope.** Dialogs that open while no abx action is running (between commands, or during snapshot/text/
screenshot/wait): those still time out and hand off (exit 3), unchanged. Custom prompt text (accept uses the prompt's
default, as pressing OK would). File-chooser / print / auth dialogs. Real sites.

**Done when / proof.**
- Unit: `abx/tests/test_dialog.py` (CDP event handler closes a dialog mid-call; `Run.on_dialog` policy, pause and
  report line; `--dialog` flag parsing; `human.dialog_ms`) red before, green after; full suite green.
- Allowlist: `Page.enable`, `Page.handleJavaScriptDialog` added, recorded in DECISIONS.md and TELLS.md.
- Integration (`stealth-check/t_abx.py`, local `stealth-check/www/dialog.html`): alert/confirm/prompt each reported
  with their text and closed (page shows `confirm false` / `confirm true` / `prompt "probe default"` / `alert closed`);
  the page-measured time the dialog was open is ≥ 500 ms; probe still shows no cdpNow/cdpEver, no focus steal.

**Tier.** High (two new CDP methods, input/stealth behaviour) — run by the orchestrator as coder r1 with tests first.
