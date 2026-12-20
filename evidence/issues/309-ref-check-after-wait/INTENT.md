# #309 intent (coder r1, burn-down loop 5)

**Goal.** A ref act (`click`, `hover`, `type`, `select`, `upload` on `e<N>` or `f<K>e<N>`) refuses with
`stale ref, run snapshot`, and sends no input, when the page, or an out-of-process frame on the ref's way to its node,
shows another document after the act's pacing wait than the one the snapshot read. Today `check_ref` and, for `type`,
`select` and `upload`, `frame_tab` check those documents before `act` calls `pacer.before`, which can sleep for
seconds; a load into a new renderer process during that sleep gives the old backend id to another node, and abx
presses it and prints `ok`.

**Out of scope.** The time between the check after the wait and the press (the pointer's move, a few hundred ms), which
no identity read can close; in-process frames (their nodes are numbered in the parent's process, which never reuses a
number, as the fix that bound refs to documents decided, #282); acts on a point (`click 300,200`); real websites; new CDP methods.

**Done when / proof.**
- Unit, `abx/tests/test_stale_ref.py` with its fake Chrome (written for #282) and the whole `act`: a stubbed `pacer.before` loads the
  same URL in a new process (page) or the frame's next step in a new process (frame) during the wait. `click`,
  `hover` and `type` on a page ref, and on a frame ref, end in `stale ref, run snapshot` with no input event. On
  main's code the page cases and the frame case of `type` press or move onto another node (red run, `r1-coder/red.txt`).
- A ref whose documents did not change during the wait still acts with the whole `act` (no false refusal).
- Full unit suite green; tests-untouched diff empty after the tests commit.

**Tier.** small: one module (`abx/abx/cli.py`), no new CDP method (the check after the wait uses the isolated-world
eval `check_ref` already runs), no new input; the change only withholds input.
