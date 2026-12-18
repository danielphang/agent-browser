## P1

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Make the agent's browser a real Chrome on your own machine, drive it only through calls a page cannot observe, and make every input look like it came from a hand. Then sites see what they would see from you.

The risk that remains goes to a human on purpose: challenges, and anything that commits.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign of a challenge and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: When a JavaScript dialog hangs, abx also exits 3, with `page not responding`, and you close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac, moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. Keep the inner shape. An issue goes to a coder, then through verifier rounds and reviewer rounds to a gatekeeper, with raw evidence, a mechanical gate and an independent learning reviewer. This shape is right, and it produced the 40 merges.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong in two ways: one long conversation is the only place that holds loop state, and a whole loop runs as one Workflow call, with all the bookkeeping at the end.
3. Each orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops. The pattern is **stateless shifts over a durable ledger**.
4. To recover from a crash, **re-plan from durable state**. Keep Workflow resume only as an optimisation within the same session.
5. The "two lanes" in loop 4 were one serial queue. Lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. That is why the run lasted long enough to hit a weekly limit. This is the biggest throughput fact, and nobody has acted on it.

## P5

### Review of the first factory proposal: what to change

- **Runner.** The first proposal treated the headless runner as the goal and interactive shifts as the starting point. For limits, the docs reverse that: an interactive session pauses, and a headless one fails. The proposal also missed the 10-minute `-p` wait cap.

- **Record less.** Two event kinds replace five. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** become charter fields instead of optional extras.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

Why the loop record is a GitHub issue:

- A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch holding one JSON file, updated with plain pushes only. It costs a second worktree and buys little.

## P7

Status at merge: **merged under the "at the cap" branch of the merge rule**, at head 46bd009 (the merge of origin/main 53960da). No blocking finding and no failed check is open.

The last verifier round passed (round 3, rvf1). The last review round passed with fixes (r2): no blocking findings, one should-fix (RR1) and two nits (RR2, RR3). The review loop had used both of its reviewer rounds, so the should-fix and the open nits were deferred to #256 (see "Deferred") without another fix wave. The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below is a fresh `report.py` run.

## P8

## Deferred

Moved to follow-up issue **#146** (Follow-up to #106):
- After the user picks "Leave" (or after a slow close), the agent's state still names the closed tab, so the next command opens a fresh agent window instead of the opener. (verifier r2 / C106-rf1-1)
- Nit: `cmd_back` reads history before the pacer wait. (R106-1)
- Nit: `test_back_close.py` has leftover visibility scaffolding. (R106-2)

A stale heading in DECISIONS.md (R106-3) was fixed before merge.

Also filed as #145: `back` in the agent window lands on `about:blank`. This was pre-existing, and this PR does not change it.

## P9

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- The rename covers every role that is not a control, `generic` and all the others. A contenteditable heading now shows as `textbox` under the same ref.
- In a designMode document the root is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is not used for this, because Chrome ignores some wrappers inside editors.
- Search with `--find` also matches a line's value. This only adds hits.
- Listing the text of a long textarea, input or role=textbox editor was dropped: rf1 chose it, and rf2 withdrew it. Those editors render as on main.
- The gatekeeper deferred the three review nits to #321 instead of giving them a fix wave, because none changes behaviour.
