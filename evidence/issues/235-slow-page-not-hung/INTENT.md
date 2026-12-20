# #235: a page that is only slow to load is not "page not responding"

**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off
("page not responding (JS dialog open, or page hung)"). Once a cross-document navigation has started, Chrome holds
every call to the page until the new page commits, but it still answers a screenshot. A JS dialog, a busy script or a
crash stops even that. `back`, `click` and the other acts ride out the hold and print their usual lines (`settle:
timeout`, `url=` or `url=?`) with exit 0. `wait --text` keeps waiting until its own `--timeout`. A call that is still
held at its timeout, such as `open`'s 30 s `Page.navigate` to a slow site or `snapshot`'s AX read, ends in exit 1,
`error: the page is still loading …`. A page that a JS dialog or a busy script holds keeps exit 3.

**Out of scope.**
- Calls on an out-of-process iframe's own session. Chrome refuses a screenshot there ("Command can only be executed on
  top-level targets", `r1-coder/repro/spike_calls.txt` H), so they keep main's behaviour.
- `back` (or any act but `open`) started while a page is still loading: it exits 1 "still loading". (Added in r1:
  `open` does leave a loading tab, as it leaves a crashed one. Without that the branch was 15 s slower than main at
  the same dead end, `r1-coder/main-vs-branch.txt`, so it moved into scope with its own test and check 219.)
- Shorter per-call timeouts. A held read still costs one full 15 s call timeout before abx learns it is held. Cutting
  the timeout would turn a busy page's slow answer into a hand-off.

**Done when / proof.**
1. The issue's flow on a local route that answers after 17 s, in the gated `t_abx.py`: `abx open` a start page,
   `abx click` the link to the slow page S (exit 0, not 3), `abx click` the next page T (it sets a cookie, so Chrome
   must fetch S again), `abx back`. `back` prints `url=S` (or `settle: timeout`) with exit 0, and the server sees S
   twice.
2. The comment's widening, in `t_abx.py`: `abx open` of a page that answers after 33 s exits 1 with `the page is still
   loading`, not 3. Then `abx wait --text "<its text>" --timeout 60` exits 0 once the page arrives.
3. Unit tests (`abx/tests/test_slow_page.py`) drive `cli.main` against a fake Chrome that holds page calls until a
   commit and answers browser-side calls at once, as Chrome 158 does (`r1-coder/repro/spike_held.txt`,
   `spike_calls.txt`). Covered: back, click, `wait` (found, and its own timeout), `snapshot` while still loading
   (exit 1), and `wait` on a page a dialog holds (exit 3). Red on main, green on the branch.
4. A dialog still hands off. `test_hung_page.py` (#185's test) passes unchanged, and so does `t_abx.py` check 213 (an
   alert a page opens while `wait` reads it gives exit 3).

**Tier.** Standard: two modules (`page.py`, `cli.py`) and the exit code an agent stops on. No new CDP method:
`Page.captureScreenshot` is already on the allowlist and already used for this probe (`Tab.crashed`, #289). The brief
has the coder write the failing tests first.
