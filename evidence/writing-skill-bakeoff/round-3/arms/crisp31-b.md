## P1

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if:

- the agent's browser is a real Chrome on your own machine,
- it is driven only through calls a page cannot observe, and
- every input looks like a hand.

By design, a human handles the remaining risk: challenges and anything that commits.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also makes abx exit 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

You ask an AI agent a question, and the answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, and payments.

## P4

1. Keep the inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate,
   independent learning reviewer). It is right, and it produced the 40 merges.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong: one long conversation alone holds loop state, and a
   whole loop runs as one Workflow call, with all bookkeeping at the end.
3. Use **stateless shifts over a durable ledger**. An orchestrator session lives for one batch: it boots from a skill,
   rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. To recover from a crash, **re-plan from durable state** rather than use Workflow resume. Keep resume only as a
   same-session optimisation.
5. Nobody has acted on the biggest throughput fact: the "two lanes" were one serial queue. In loop 4, lane A ran 307
   agents for 101.2 agent-hours, and lane B ran 39 agents and went idle at hour 5.3 of 103. That serial queue is why the
   run was long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: interactive pauses and headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues, so they have one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Move them from optional extras to charter fields.

- **Correction.** The first proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a
scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue rather than a file in the repo. A file on `main` needs a PR per update and a clean
main checkout, and the skill doesn't authorise a direct push to main. A file on local disk is what just failed.
`gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list. The issue log is
append-only, so there is nothing to merge, and the owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only.
It costs a second worktree and gains little.

## P7

Status at merge: **merged under the "at the cap" branch of the merge rule.** The head at merge is 46bd009, the merge of
origin/main 53960da. No blocking finding and no failed check is open.

The last verifier round (rvf1, round 3) passed. The last review round (r2) passed with fixes: 0 blocking, one
should-fix (RR1), and two nits (RR2, RR3).

The review loop used both of its reviewer rounds, so the should-fix (RR1) and the open nits are deferred to #256 (see
"Deferred") instead of going to another fix wave. The nit that this report lacked the last two rounds (RR3) is closed:
the Gates section below is a fresh `report.py` run.

## P8

## Deferred

Deferred to follow-up issue **#146** (Follow-up to #106):

- Verifier finding (verifier r2 / C106-rf1-1): after the user picks "Leave", or after a slow close, the agent's state
  still names the closed tab. So the next command opens a fresh agent window instead of the opener.
- Nit (R106-1): `cmd_back` reads history before the pacer wait.
- Nit (R106-2): `test_back_close.py` has leftover visibility scaffolding.

The stale `DECISIONS.md` heading (R106-3) was fixed before merge.

Also filed as #145: `back` in the agent window lands on `about:blank`. That behaviour is pre-existing, and this PR
doesn't change it.

## P9

These decisions are recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed. The rename is not limited to `generic`. A contenteditable heading now
  shows as `textbox` under the same ref.
- The root of a designMode document is left out, so that editor gets one line: the line for its body.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is
  not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. Matching on the value only adds hits.
- A choice made in rf1, to list the text of a long textarea, input, or role=textbox editor, was withdrawn in rf2. Those
  editors render as on main.
- The gatekeeper deferred the three review nits to #321 instead of giving them a fix wave, because none changes
  behaviour.
