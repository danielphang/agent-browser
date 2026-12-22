# Issue #351: `abx forward`

- **Goal**: `abx forward` goes one page forward in the agent's tab, as Cmd+] does, so an agent can undo a `back`.
  It loads the next history entry with the call `back` uses (`Page.navigateToHistoryEntry`), paced on that entry's
  site (#275), settles and prints the usual act lines. At the newest entry it exits 1 with
  `error: no next page in this tab` and sends nothing. A "Leave site?" it raises is handed to the user (exit 3), and
  `--dialog accept` leaves, as with `back`.
- **Out of scope**: a back/forward-cache restore going forward still counts as an answer from the site (#318);
  `forward` in a crashed tab or one Chrome holds while a page loads (only `open` and `back` go on there, #334);
  any new CDP method.
- **Done when / proof**:
  - `t_abx.py`: open hist-a, click to hist-b, click to hist-c, `back`, `forward`: `forward` prints `url=` of hist-c
    and the page shows navigation type `back_forward`, in 3 of 3 fresh runs.
  - `forward` at the newest entry exits 1 with `error: no next page in this tab` and nothing sent (unit test with
    the fake Chrome, and `t_abx.py`).
  - `forward` on leaveguard.html after a click on it exits 3 with the "Leave site?" hand-off, as `back` does
    (unit test and `t_abx.py`).
  - Unit tests with the fake Chrome cover both paths and the pacing on the next entry's site;
    `abx/tests/test_allowlist.py` passes unchanged.
  - `skills/browser/SKILL.md` lists `forward` among the act commands and describes it; `DESIGN-abx.md` and
    `README.md` too.
- **Tier**: small. One module (`abx/abx/cli.py`), no new CDP method; the coder writes the failing tests first.
