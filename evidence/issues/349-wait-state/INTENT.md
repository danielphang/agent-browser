# Intent: `abx wait` on a control's state (#349)

**Goal.** An agent can wait for one snapshot ref to reach a state before it acts:
`abx wait --ref e12 --state enabled|disabled|expanded|collapsed|checked|unchecked`, or
`abx wait --ref e12 --value "<text>"` for a field whose value comes to hold the text. The state is the one `snapshot`
prints for that node (its accessibility node), so `(disabled)` in a snapshot and `--state enabled` read the same thing.
The ref is checked as an act checks it: a ref from an older document is refused with `stale ref, run snapshot`, also
when the page loads another document during the wait. On a timeout abx exits 1 and names the state the node is in.

**Out of scope.** Waiting on states other than the seven the issue lists (pressed, selected, focused, ...); a wait on
more than one ref; any new CDP method; changing how `--text`, `--gone` or `--url` behave.

**Shape.** `--ref` goes with exactly one of `--state` or `--value`, and with nothing else; anything else is a usage
error (exit 2). The state reads the node's AX properties: `disabled`, `expanded` and `checked` as `snapshot` lists
them; `enabled` is not disabled; `collapsed` and `unchecked` need the node to have an expanded or checked state at all,
so a plain button is neither (a wait on it must not report a success that did not happen). A node the AX tree hides
(display:none, aria-hidden) is in no state; a node that has left its document is a stale ref.

**Stealth.** No new CDP method: `Accessibility.getFullAXTree` (as `snapshot` and `select` read it), isolated-world
reads, and `DOM.resolveNode` + `Runtime.callFunctionOn` (as acts use) only when the node is missing from the AX tree.
An AX read stalls a big page's main thread (TELLS B14), so the wait reads the tree at its start, then at most once
per 9 x the last read's time: past the first read, at most about a tenth of the wait, the bound B14 already holds
`wait --text`'s frame listing to.

**Done when / proof.**
- Unit tests (`abx/tests/test_wait_state.py`) red before the change, green after: the state mapping for all seven
  conditions, the timeout messages, the usage errors, stale refs (before the wait and from a load during it, including
  a new document whose node with the same id is already enabled), a removed node, a hidden node, a frame ref, the
  AX-read pacing, and no `Input.*` call.
- Integration (`stealth-check/t_abx.py`, lane ports 9341/8781): on `waitstate.html`, 3 of 3 fresh loads, each of
  `wait --ref <From> --value SFO`, `wait --ref <Continue> --state enabled` and (after `click` Fare details)
  `wait --ref <Fare details> --state expanded` starts before the page's logged change and exits 0 at most 0.5 s after
  it; a timeout names the current state; a ref from before a reload is refused as `click` refuses it; the probe counts
  no click, key, mouse move or wheel during the waits.
- SKILL.md, DESIGN-abx.md, README.md and TELLS B14 describe the option.

**Deviation from the issue's fixture.** The issue suggests `spinner.html`, with a disclosure that expands 2 s
after its click and a Continue button disabled for 4 s. This issue gets its own page instead,
`stealth-check/www/waitstate.html`. The `wait --gone` checks on `spinner.html` (#348) time the Search click's settle
against a 3 to 8 s overlay, and timers on the same page would change its text during that settle. A `click` settles
for 1.5 s or more (the two clicks on spinner.html in #348's integration run took 2.3 and 2.7 s), so a 2 s expansion
could land before the next command's wait begins, and the wait would prove nothing. On waitstate.html the From field
fills in 3 s after load, Continue is enabled 5 s after load, and Fare details expands 4 s after its click (as
spinner.html's Sort link pushes its URL 4 s after its click), so each wait starts before its change.

**Tier.** small (one command's option, two modules, no new CDP method; the AX-read pacing is the stealth-relevant part).
