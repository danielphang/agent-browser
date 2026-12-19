## P1

### The problem

Agents struggle to reach the page that answers a question like "which Saturday slots are open?", even though they can reason about the question. The alternatives each fall short:

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if three things hold:

- The agent's browser is a real Chrome on your own machine.
- It is driven only through calls a page cannot observe.
- Every input looks like a hand.

By design, the remaining risk goes to a human: challenges and anything that commits.

## P2

### Hand a challenge to the person

When the site shows "Just a moment…" or a captcha, this happens:

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. Then it reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. Keep the inner shape. It is right, and it is the part that produced the 40 merges. The inner shape is
   issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a mechanical gate and an
   independent learning reviewer.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong: one long conversation alone holds loop state,
   and one Workflow call covers a whole loop, with all bookkeeping at the end.
3. Use the pattern **stateless shifts over a durable ledger**. An orchestrator session lives for one batch. It
   boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. To recover from a crash, **re-plan from durable state**, not Workflow resume. Keep resume only as a
   same-session optimisation.
5. Nobody has acted on the biggest throughput fact: in loop 4, the "two lanes" were one serial queue. Lane A ran
   307 agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. That serial queue is
   why the run was long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from existing artifacts.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** The first proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue, not a file. A file on `main` needs a PR per update and a clean main checkout,
and the skill doesn't authorise a direct push to main. A file on local disk is what just failed.

A GitHub issue fits for three reasons:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file, using plain
pushes only. It costs a second worktree and buys little.
