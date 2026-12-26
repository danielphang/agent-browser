# Add the seven missing tests the follow-up pass found (#475)

- **Goal**: each of the seven behaviours the issue lists gets a test or integration check that fails when that
  behaviour breaks: the covered-click message when a CDP call fails while naming the cover (`Tab.cover`), the
  typed-URL headers of an `abx open` from a loaded page, a frame captcha that clears and returns in the same frame
  document, the 540 s default pacing-wait limit, the "Leave site?" hand-off after `click` and `press`, input during
  `type --settle` other than keys and clicks, and a 503 start page keeping its site's backoff streak.
- **Out of scope**: any change under `abx/abx/`, `skills/`, `DESIGN-abx.md`, `TELLS.md` or `DECISIONS.md`. No existing
  test or check line changes: the diff under `abx/tests/` and `stealth-check/t_abx.py` adds lines only.
- **Done when / proof**:
  - The full unit suite passes on the branch, with the new tests included.
  - `r1-coder/red.txt`, from `r1-coder/mutants.py`: each new unit test passes on main's code and fails with the
    mutant the issue names (`except ZeroDivisionError` in `name_cover`, `looked[:1]` in `check_challenge`,
    `MAX_WAIT_S` 0, 3 and 3000, a `beforeunload` hand-off only for `back` and `open`, `(0, 429)` in
    `Pacer.response`).
  - The two new `t_abx.py` checks, replayed offline on the header log, probe log and transcript of main's last
    recorded integration run, pass on that run and fail on a copy of it with the broken behaviour written in
    (`r1-coder/replay.txt`). The live integration run belongs to lane A and is not run here.
- **Tier**: small. Tests only; no abx code, no CDP method, no state format.
