## P1

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. Each common way in has a catch:

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3, with `page not responding`, and you close it.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac, moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. The inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate, independent learning reviewer) is right, and it is the part that produced the 40 merges. Keep it.
2. The outer shape is wrong. One long conversation is the only place loop state lives, and one Workflow call is the unit of a whole loop, with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. The pattern is **stateless shifts over a durable ledger**. An orchestrator session lives for one batch: it boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Crash recovery is **re-plan from durable state**, not Workflow resume. Resume stays only as a same-session optimisation.
5. The biggest throughput fact nobody has acted on: in loop 4, lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue, which is why the run was long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **A smaller record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues, so they have one home, and you can read it.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why a GitHub issue for the loop record rather than a file in the repo:

- A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only. It costs a second worktree and buys little.
