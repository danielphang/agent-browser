## P1
### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand. The remaining risk goes to a human on purpose: challenges and anything that commits.

## P2
### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3
abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac, moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page and answers you. It hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4
1. The inner shape is right and produced the 40 merges. Keep it. It runs issue → coder → verifier rounds → reviewer rounds →
   gatekeeper, with raw evidence, a mechanical gate and an independent learning reviewer.
2. The outer shape is wrong, so yes, move to ephemeral orchestrators. Today one long conversation is the only holder
   of loop state. One Workflow call covers a whole loop, with all bookkeeping at the end.
3. The pattern is **stateless shifts over a durable ledger**. An orchestrator session lives for one batch and boots
   from a skill. It rebuilds its picture from GitHub plus per-issue files, and it writes a handoff before it stops.
4. Crash recovery **re-plans from durable state**. Workflow resume stays only as a same-session optimisation.
5. Nobody has acted on the biggest throughput fact: the "two lanes" were one serial queue. In loop 4, lane A ran 307
   agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. The serial queue made the run
   long enough to meet a weekly limit.

## P5
### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Move them from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6
Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue. A file in the repo fits worse:

- A file on `main` needs a PR per update and a clean main checkout. A direct push to main is outside what the skill
  authorises.
- A file on local disk just failed.

The issue works with what exists:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only.
It costs a second worktree and buys little.

## P7
The change merged under the "at the cap" branch of the merge rule (head 46bd009, the merge of origin/main 53960da).
No blocking finding and no failed check is open.

- The last verifier round passed (rvf1, round 3).
- The last review round passed with fixes (r2): 0 blocking, one should-fix (RR1) and two nits (RR2, RR3).

The review loop used both of its reviewer rounds. So the should-fix (RR1) and the open nits are deferred (#256; see
"Deferred"). They did not go to another fix wave. The nit that this report lacked the last two rounds is closed (RR3):
the Gates section below is a fresh `report.py` run.

## P8
## Deferred

These items are deferred to a follow-up issue (#146, "Follow-up to #106"):
- After the user picks "Leave" (or after a slow close), the agent's state still names the closed tab. The next command
  then opens a fresh agent window. It does not open the opener. (verifier r2 / C106-rf1-1)
- Nit: `cmd_back` reads history before the pacer wait (R106-1).
- Nit: `test_back_close.py` has leftover visibility scaffolding (R106-2).

A stale DECISIONS.md heading was fixed before merge (R106-3).

A separate issue is also filed (#145): `back` in the agent window lands on `about:blank`. This is pre-existing, and
this PR did not change it.

## P9
These choices are recorded in `DECISIONS.md` under "An editing host with no control role is a textbox line":

- Every role that is not a control is renamed. This covers more than `generic`. A contenteditable heading now shows
  as `textbox` under the same ref.
- The root of a designMode document is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is not
  used, because Chrome ignores some wrappers inside editors.
- The `--find` option also matches a line's value. This only adds hits.
- An earlier choice to list the text of a long textarea, input or role=textbox editor was withdrawn (made in rf1,
  withdrawn in rf2). Those editors render as on main.
- The gatekeeper deferred the three review nits (#321) because none changes behaviour. They got no fix wave.

## P10
**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads,
`Page.enable`, the AX tree, layout, hit tests) until the new page commits. Chrome answers browser-side calls (history,
input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`). So a held read raised `TimeoutError` after 15 s, and
`Run.main` took every `TimeoutError` for a dialog or a hung page. A dialog also stops the screenshot, so the
screenshot tells the two apart.

## P11
The new observe command `abx tabs` lists the agent's tab chain (`abx/abx/cli.py`, +20 lines).

- It makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open.
- It prints one `- <url> · <title>` line per tab, root first. Each tab is indented under the tab that opened it. The
  current tab's line ends in `(current)`.
- If a tab on the chain opened a tab and abx did not switch to it, that tab is listed under its opener. The tabs that
  tab opened are not listed.
- A tab with no opener (one the user opened, another agent's window) is never listed.
- The command is not paced and sends nothing to any page. No CDP method is added.

Docs changed as follows:

- `skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`.
- `README.md` and `DESIGN-abx.md` describe the command.
- DESIGN's non-goal line now says switching tabs stays out. Switching would need `Target.activateTarget` or
  `Page.bringToFront`, and both are on the never list.
- `DECISIONS.md` records the decision.

Closing a tab in the middle of the chain does not cut the chain. Chrome then reports the closed tab's opener as the
opener of the tabs it opened. A fix wave corrected DESIGN, DECISIONS and INTENT on this point (rf1; V350-1,
`rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).

## P12
Two typing checks failed in the parallel A2 run, likely because the previous command's trailing key-up landed inside
the next command's window. The failed checks were the late-focus icon check (#164 V1) and the custom-select check
(#164 RV1).

- Each failed check first logged a key-up for `e` on `latefield` or `latefield2`. That key is the last key the
  preceding `type … "late"` command sent.
- `keys_in` counts keys from 300 ms before a command starts (`in_window`, `pad_ms=300`).

This cause is inferred from the logged keys and has not been reproduced. Both checks passed in the default run and in
the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake. This PR ran one rerun, as its task asked.
No comment was posted on #340.
