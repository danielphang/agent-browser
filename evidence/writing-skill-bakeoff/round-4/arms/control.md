## P1

### The problem

Agents can reason about a question like "which Saturday slots are open?", but they struggle to reach the page that answers it. Each way of reaching it falls short:

- **A plain HTTP fetch** gets a stripped page or a block, and it can get your real account flagged.
- **Automation frameworks such as Playwright and Puppeteer** send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- **Cloud browsers** come from a data-centre address that sites distrust.

### The bet

Suppose the agent's browser:

- is a real Chrome on your own machine,
- is driven only through calls a page cannot observe, and
- sends every input the way a hand would.

Then sites see what they would see from you. The remaining risk is handed to a human on purpose: challenges, and anything that commits.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also causes exit 3, with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer lives on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. **Keep the inner shape.** Issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a
   mechanical gate and an independent learning reviewer. It is right, and it is the part that produced the 40 merges.
2. **Change the outer shape.** Today one long conversation is the only holder of loop state, and one Workflow call
   is the unit of a whole loop, with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. **The pattern is stateless shifts over a durable ledger.** An orchestrator session lives for one batch. It boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. **Crash recovery is re-plan from durable state, not Workflow resume.** Resume stays only as a same-session
   optimisation.
5. **The "two lanes" were one serial queue.** This is the biggest throughput fact nobody has acted on. In loop 4,
   lane A ran 307 agents for 101.2 agent-hours; lane B ran 39 agents and went idle at hour 5.3 of 103. That is why
   the run was long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the starting point. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the five event kinds to two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues, so they have one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Move them from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad or a session directory to be correct; it may use them to be faster.

Why the loop record is a GitHub issue rather than a file:

- **A file in the repo, on `main`,** needs a PR per update and a clean main checkout. A direct push to main is
  outside what the skill authorises.
- **A file on local disk** is what just failed.
- **A GitHub issue** works with what is already allowed: `gh issue comment` and `gh issue view` are already in
  `.claude/settings.json`'s allow list. The log is append-only, so there is nothing to merge, and the owner can
  read it from a phone.

Alternative if you prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It
costs a second worktree and buys little.

## P7

**Status at merge: merged under the "at the cap" branch of the merge rule.** Head 46bd009, the merge of
origin/main 53960da.

- No blocking finding and no failed check is open.
- The last verifier round (rvf1, round 3) passed.
- The last review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3).
- The review loop used both of its reviewer rounds, so RR1 and the open nits are deferred to #256 (see
  "Deferred") rather than sent to another fix wave.
- RR3 (this report lacked the last two rounds) is closed: the Gates section below is a fresh `report.py` run.

## P8

## Deferred

Deferred to follow-up issue **#146** (Follow-up to #106):

- **verifier r2 / C106-rf1-1:** after the user picks "Leave" (or after a slow close), the agent's state still names
  the closed tab, so the next command opens a fresh agent window instead of using the opener.
- **R106-1 (nit):** `cmd_back` reads history before the pacer wait.
- **R106-2 (nit):** leftover visibility scaffolding in `test_back_close.py`.

Fixed before merge: R106-3 (stale DECISIONS.md heading).

Also filed: **#145**: `back` in the agent window lands on `about:blank`. This is pre-existing and not changed by
this PR.

## P9

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- **Every non-control role is renamed, not only `generic`.** A contenteditable heading now shows as `textbox`
  under the same ref.
- **A designMode document's root is left out**, so that editor gets one line: its body's.
- **Editor membership follows the control a node is listed under, not its AX parent.** A focusable node counts as
  part of an editor when the control it is listed under is editable. Its AX parent is not used, because Chrome
  ignores some wrappers inside editors.
- **`--find` also matches a line's value.** This only adds hits.
- **rf2 withdrew one of rf1's choices:** listing the text of a long textarea, input or role=textbox editor. Those
  render as they do on main.
- **Gatekeeper:** the three review nits were deferred to #321 rather than given a fix wave, because none changes
  behaviour.

## P10

**Goal.** A page whose site takes more than abx's 15 s call timeout to answer no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page that a JS dialog or a busy script
holds.

**Root cause.** Once a cross-document navigation has started, and until the new page commits, Chrome treats calls
in two ways (`r1-coder/repro/spike_calls.txt`):

- It holds every call that reaches the page: reads, `Page.enable`, the AX tree, layout, hit tests.
- It answers browser-side calls at once: history, input, a screenshot.

So a held read raised `TimeoutError` after 15 s, and `Run.main` took every `TimeoutError` for a dialog or a hung
page. A dialog also stops the screenshot, which is what tells the two apart.

## P11

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines).

**What it does**

- Makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open.
- Prints one `- <url> · <title>` line per tab, root first, with each tab indented under the tab that opened it.
  The current tab's line ends in `(current)`.
- Lists a tab that a tab on the chain opened without abx switching to it, under its opener. The tabs that tab
  opened are not listed.
- Never lists a tab with no opener (one the user opened, another agent's window).
- Is not paced and sends nothing to any page. No CDP method is added.

**Docs**

- `skills/browser/SKILL.md` gets an `abx tabs` entry with an example, and a pointer from `back`.
- `README.md` and `DESIGN-abx.md` describe the command. DESIGN's non-goal line now says switching tabs stays out:
  it would need `Target.activateTarget` or `Page.bringToFront`, both on the never list.
- `DECISIONS.md` records the decision.

**rf1 fix wave.** It corrected DESIGN, DECISIONS and INTENT: closing a tab in the middle of the chain does not cut
the chain, because Chrome then reports the closed tab's opener as the opener of the tabs it opened (V350-1,
`rf1-coder/repro-s4.txt`; confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).

## P12

Two typing checks failed in the parallel A2 run:

- the late-focus icon check (#164 V1)
- the custom-select check (#164 RV1)

**Symptom.** The first thing each check logged was a key-up for `e` on `latefield` or `latefield2`. That key is the
last key the preceding `type … "late"` command sent.

**Likely cause (inferred, not reproduced).** `keys_in` counts keys from 300 ms before a command starts
(`in_window`, `pad_ms=300`). So the likely cause is the previous command's trailing key-up landing inside the next
command's window. This cause is inferred from the logged keys and has not been reproduced.

**Other runs.** Both checks passed in the default run and in the A2 rerun. The diff changes only ports and paths.

**Process.** The new Gates rule asks for 3 repeats before a FAIL counts as a flake; this PR ran one rerun, as its
task asked. No comment was posted on #340.
