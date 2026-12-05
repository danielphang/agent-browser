# Issue #2 — `not clickable (covered by div)` should name the cover and its close button

- **Goal**: when `abx click`/`abx type` refuses an element because something else is on top, the error names the
  cover the way the snapshot would (role and accessible name) and, when the cover has one, gives the ref of its
  close/dismiss control: e.g. `error: not clickable (covered by dialog "2027 Links Card" (close: e289))`. Clicking
  that ref closes the cover, after which the original click works. The cover is found from the same accessibility
  tree `snapshot` uses (`Accessibility.getFullAXTree`, already allowlisted): nearest dialog among the hit node's
  ancestors, else a dialog inside the hit node (a backdrop that wraps the dialog), else the nearest named ancestor,
  else any dialog on the page (a backdrop beside the dialog). No cover found: unchanged `covered by <tag>`.
- **Out of scope**: covers inside iframes (stays `covered by iframe`); clicking the close button automatically;
  changing `snapshot` output (issue #3); any new CDP method.
- **Done when / proof**:
  - unit tests in `abx/tests/test_cover.py` (fixture AX trees: backdrop wrapping a dialog, hit inside a dialog,
    backdrop beside a dialog, named non-dialog cover, no close button, unnamed cover) red before, green after;
  - integration (`stealth-check/t_abx.py`, local `stealth-check/www/modal.html`, throwaway Chrome on 9335):
    `abx click <link under modal>` exits 1 with `covered by dialog "2027 Links Card" (close: eN)` and the link gets
    no mousedown; `abx click eN` exits 0 and the modal is gone; `abx click <link>` then exits 0 and the probe logs
    the click on the link. The existing `covered by` check on index.html still passes.
  - allowlist test green (no new CDP method).
- **Tier**: small (one module, page.py, plus docs; easy to undo). The extra AX-tree fetch happens only on the
  error path and uses a method snapshot already sends.
