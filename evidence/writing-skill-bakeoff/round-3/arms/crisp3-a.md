## P1

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if all of these hold:

- The agent's browser is a real Chrome on your own machine.
- It is driven only through calls a page cannot observe.
- Every input looks like a hand.

The remaining risk is challenges and anything that commits, and it goes to a human on purpose.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window for you to use. Nothing tries to solve or dodge the challenge.

**If it fails**: When a JavaScript dialog hangs, abx also exits 3, with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings and payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. Keep the inner shape: the issue → coder → verifier rounds → reviewer rounds → gatekeeper chain, with raw evidence, a mechanical gate and an independent learning reviewer. It is right, and it produced the 40 merges.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong. One long conversation alone holds loop state, and one Workflow call runs a whole loop, with all bookkeeping at the end.
3. Run **stateless shifts over a durable ledger**. Each orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. To recover from a crash, **re-plan from durable state**. Keep Workflow resume only as a same-session optimisation.
5. Nobody has acted on the biggest throughput fact: in loop 4, the "two lanes" were one serial queue. One lane (A) ran 307 agents for 101.2 agent-hours. The other lane (B) ran 39 agents and went idle at hour 5.3 of 103. The serial queue made the run long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **Change the runner plan.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: an interactive shift pauses, and the headless runner fails. The proposal also missed the 10-minute `-p` wait cap.

- **Record less.** Cut the event kinds from five to two. Phase and shift-start can be derived from existing artifacts.

- **Move owed decisions** from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Define done as merged.** The ledger PR closes the loop issue.

- **Make budget and intake charter fields.** The first proposal had them as optional extras.

- **Fix a wrong claim about compaction.** The first proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list. The log is append-only, so there is nothing to merge. The owner can read it from a phone.

A file in the repo was the other candidate. A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk just failed.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only. It costs a second worktree and gains little.

## P7

The change **merged under the "at the cap" branch of the merge rule.** No blocking finding and no failed check is open. At merge, the head was commit 46bd009, the merge of origin/main at 53960da.

The last verifier round (round 3, rvf1) passed. The last review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop had used both of its reviewer rounds. So the should-fix and the open nits are deferred to issue #256 (see "Deferred"). They were not sent to another fix wave.

The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below comes from a fresh `report.py` run.

## P8

## Deferred

These findings moved to a follow-up issue (#146, "Follow-up to #106"):

- After the user picks "Leave", or after a slow close, the agent's state still names the closed tab. The next command should go to the opener, but it opens a fresh agent window (verifier round 2, C106-rf1-1).
- `cmd_back` reads history before the pacer wait (nit, R106-1).
- Leftover visibility scaffolding remains in `test_back_close.py` (nit, R106-2).

A stale heading in `DECISIONS.md` (R106-3) was fixed before merge.

Also filed separately (#145): `back` in the agent window lands on `about:blank`. That behaviour is pre-existing, and this PR did not change it.

## P9

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Every role that is not a control is renamed, `generic` and all others. A contenteditable heading now shows as `textbox` under the same ref.
- The root of a designMode document is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. The extra matching only adds hits.
- A long textarea, input or role=textbox editor renders as on main. An earlier choice to list its text (rf1) was withdrawn later (rf2).
- The gatekeeper deferred the three review nits to issue #321, because none changes behaviour. The nits got no fix wave.
