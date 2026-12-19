## P1

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers the question.

- A plain HTTP fetch gets a stripped page or a block. It can also get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address, and sites distrust those addresses.

### The bet

Sites see what they would see from you if the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand.

Challenges, and anything that commits, go to a human on purpose. They are the remaining risk.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of the challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: If a JavaScript dialog hangs, abx also exits 3 with `page not responding`, and you close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key and scrolls with the wheel. Then it reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web for you in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. Keep the inner shape, the path each issue takes: issue → coder → verifier rounds → reviewer rounds → gatekeeper,
   with raw evidence, a mechanical gate and an independent learning reviewer. This shape is right, and the 40 merges
   came from it.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong. One long conversation alone holds the loop state,
   and one Workflow call covers a whole loop, with all bookkeeping at the end.
3. Run the loop as **stateless shifts over a durable ledger**. Each orchestrator session lives for one batch. It boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. After a crash, **re-plan from durable state**. Don't recover with Workflow resume; keep resume only as a
   same-session optimisation.
5. The biggest throughput fact nobody has acted on: in loop 4, the "two lanes" were one serial queue. Lane A ran
   307 agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. The single queue is why
   the run was long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: an interactive session pauses and a headless one fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Reduce the five event kinds to two. Phase and shift-start can be derived from existing artifacts.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** become charter fields. They were optional extras.

- **Correction:** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md as re-read, so the hook carries the job of loading AGENTS.md.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue instead of a file in the repo:

- A file on `main` needs a PR per update and a clean main checkout. A direct push to main is outside what the
  skill authorises.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file, updated by plain
pushes only. It costs a second worktree and buys little.

## P7

Status at merge: **merged under the "at the cap" branch of the merge rule.** The head was 46bd009, the merge of
origin/main 53960da. No blocking finding and no failed check is open.

- The last verifier round (round 3, rvf1) passed.
- The last review round (r2) passed with fixes. It found 0 blocking issues, one should-fix (RR1) and two nits
  (RR2, RR3).

The review loop used both of its reviewer rounds. So the should-fix and the open nits are deferred to #256 (see
"Deferred") instead of going to another fix wave. The nit that this report lacked the last two rounds (RR3) is
closed: the Gates section below is a fresh `report.py` run.

## P8

## Deferred

Deferred to follow-up issue **#146** (Follow-up to #106):

- After the user picks "Leave", or after a slow close, the agent's state still names the closed tab. The next
  command then opens a fresh agent window instead of the opener. (verifier r2 / C106-rf1-1)
- Nit: `cmd_back` reads history before the pacer wait. (R106-1)
- Nit: `test_back_close.py` still has leftover visibility scaffolding. (R106-2)

The stale DECISIONS.md heading (R106-3) was fixed before merge.

Also filed: `back` in the agent window lands on `about:blank` (#145). The behaviour is pre-existing, and this PR
did not change it.

## P9

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- The rename covers any role that is not a control, not only `generic`. A contenteditable heading now shows as
  `textbox` under the same ref.
- In a designMode document, the root is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX
  parent is not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. The extra match only adds hits.
- A long textarea, input or role=textbox editor renders as on main. The choice to list its text, made in rf1, was
  withdrawn in rf2.
- The gatekeeper deferred the three review nits to #321 instead of giving them a fix wave, because none changes
  behaviour.
