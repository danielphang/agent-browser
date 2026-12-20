## P1

### The problem

Agents can reason about a question such as "which Saturday slots are open?", but they struggle to reach the page that answers it. These approaches each have a drawback:

- **Plain HTTP fetch**: The fetch gets a stripped page or a block, and it can get your real account flagged.
- **Automation frameworks**: Frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- **Cloud browsers**: These browsers come from a data-center address that sites distrust.

### The bet

Sites see what they would see from you if these conditions hold:

- The agent's browser is a real Chrome on your own machine.
- The browser is driven only through calls that a page can't observe.
- Every input looks like a hand made it.

The remaining risk goes to a human on purpose: challenges and anything that commits.

## P2

### Hand a challenge to the person

When the site shows "Just a moment…" or a captcha, the flow is:

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: If a JavaScript dialog hangs, abx also exits 3 with `page not responding`, and you close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human, such as captchas, bookings, and payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. The inner shape is right: issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a
   mechanical gate, and an independent learning reviewer. It's the part that produced the 40 merges. Keep it.
2. The outer shape is wrong. One long conversation is the only holder of loop state, and one Workflow call is the
   unit of a whole loop, with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. The pattern is **stateless shifts over a durable ledger**. An orchestrator session lives for one batch. It boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Crash recovery is **re-plan from durable state**, not Workflow resume. Resume stays only as a same-session
   optimization.
5. Nobody has acted on the biggest throughput fact: the "two lanes" were one serial queue. In loop 4, lane A ran
   307 agents for 101.2 agent-hours, and lane B ran 39 agents and went idle at hour 5.3 of 103. That's why the run
   was long enough to reach a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the starting point. For limits, the Claude Code docs reverse that: interactive mode pauses, and headless mode fails. The proposal also missed the 10-minute wait cap for `-p`.

- **Less record.** Five event kinds become two. You can derive phase and shift-start from existing artifacts.

- **Owed decisions.** These move from `handoff.open_decisions` to inbox issues, so they have one home that you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** These move from optional extras to charter fields.

- **Correction.** The first proposal said that `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** To be correct, a boot never needs
a conversation, a scratchpad, or a session directory. It can use them to be faster.

The loop record is a GitHub issue rather than a file in the repo, for these reasons:

- **A file on `main`** needs a PR per update and a clean main checkout. A direct push to main is outside what the
  skill authorizes.
- **A file on local disk** is what just failed.
- **A GitHub issue** works with commands already in the allow list in `.claude/settings.json`:
  `gh issue comment` and `gh issue view`. The log is append-only, so there's nothing to merge, and the owner can
  read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes
only. It costs a second worktree and gives little in return.
