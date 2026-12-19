## P1

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if:

- the agent's browser is a real Chrome on your own machine,
- that browser is driven only through calls a page cannot observe, and
- every input looks like a hand.

Challenges and anything that commits are the remaining risk, and they go to a human on purpose.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also ends in exit 3, with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question that a website can answer. The agent opens its own visible Chrome on your Mac. There it moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, and payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. Keep the inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate,
   independent learning reviewer). It is right, and it produced the 40 merges.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong: one long conversation alone holds loop state, and
   one Workflow call covers a whole loop, with all bookkeeping at the end.
3. Use **stateless shifts over a durable ledger**. Each orchestrator session lives for one batch. It boots from a
   skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. For crash recovery, **re-plan from durable state**. Workflow resume stays only as a same-session optimisation.
5. Nobody has acted on the biggest throughput fact: in loop 4, the "two lanes" were one serial queue. Lane A ran 307
   agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. Because of that single queue,
   the run lasted long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. The docs reverse that order where limits are concerned: an interactive session pauses at a limit and a headless one fails. The proposal also missed the 10-minute `-p` wait cap.

- **Record less.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues, so they have one home that you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Move them from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot is correct without a
conversation, a scratchpad or a session directory. It may use them to be faster.

The loop record is a GitHub issue rather than a file in the repo. A file on `main` needs a PR per update and a clean
main checkout, and a direct push to main is outside what the skill authorises. A file on local disk is what just
failed.

The commands `gh issue comment` and `gh issue view` are already in
`.claude/settings.json`'s allow list. The log is append-only, so there is nothing to merge. The owner can read it from
a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only.
It costs a second worktree and gains little.

## P7

**Merged under the "at the cap" branch of the merge rule.** At merge, the head was 46bd009, the merge of origin/main
53960da. No blocking finding and no failed check is open.

The last verifier round (rvf1, round 3) passed. The last review round (r2) passed with fixes and found 0 blocking
findings, one should-fix (RR1) and two nits (RR2, RR3). Because the review loop used both of its reviewer rounds, the
should-fix (RR1) and the open nits are deferred (#256, see "Deferred"). They were not sent to another fix wave.

The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below comes from a fresh
`report.py` run.

## P8

### Deferred

These items moved to follow-up issue **#146** (Follow-up to #106):

- After the user picks "Leave", or after a slow close, the agent's state still names the closed tab. The next command
  then opens a fresh agent window instead of the opener (verifier r2 / C106-rf1-1).
- `cmd_back` reads history before the pacer wait (nit, R106-1).
- Leftover visibility scaffolding remains in `test_back_close.py` (nit, R106-2).

A stale DECISIONS.md heading (R106-3) was fixed before merge.

Also filed as a separate issue (#145): `back` in the agent window lands on `about:blank`. The behaviour is
pre-existing, and this PR doesn't change it.

## P9

These decisions are recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Renaming applies to every role that is not a control, `generic` included. A contenteditable heading now shows as
  `textbox` under the same ref.
- In a designMode document, the root is left out, so that editor gets one line, from its body.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent
  is not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. Matching values only adds hits.
- The choice in rf1 to list the text of a long textarea, input or role=textbox editor was withdrawn in rf2. Those
  editors render as on main.
- The gatekeeper deferred the three review nits (#321) and gave them no fix wave, because none changes behaviour.
