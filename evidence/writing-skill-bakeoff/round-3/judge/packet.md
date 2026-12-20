# Judge packet

For each passage: the SOURCE (with its context), then candidate rewrites labelled A–G in random order. One candidate may be identical to the source; score it like any other.


---

# P1
Context: product brief for abx, a CLI that lets an AI agent drive a real, visible Chrome on the user's Mac like a person. Readers: someone new to the project.

## SOURCE

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged. Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins. Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate A

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged. Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins. Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate B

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


## P1 candidate C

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


## P1 candidate D

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block. It can also get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if the agent's browser:

- is a real Chrome on your own machine,
- is driven only through calls a page cannot observe, and
- makes every input look like a hand's.

The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate E

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Make the agent's browser a real Chrome on your own machine, drive it only through calls a page cannot observe, and make every input look like it came from a hand. Then sites see what they would see from you.

The risk that remains goes to a human on purpose: challenges, and anything that commits.


## P1 candidate F

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers the question.

- A plain HTTP fetch gets a stripped page or a block. It can also get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address, and sites distrust those addresses.

### The bet

Sites see what they would see from you if the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand.

Challenges, and anything that commits, go to a human on purpose. They are the remaining risk.


## P1 candidate G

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


---

# P2
Context: one "critical user journey" card in the abx product brief. abx exits with code 3 to hand a page to the human. Readers: someone new to the project.

## SOURCE

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks for block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate A

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window for you to use. Nothing tries to solve or dodge the challenge.

**If it fails**: When a JavaScript dialog hangs, abx also exits 3, with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate B

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of the challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: If a JavaScript dialog hangs, abx also exits 3 with `page not responding`, and you close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate C

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also makes abx exit 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate D

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also ends in exit 3, with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate E

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks for block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate F

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of the challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: If a JavaScript dialog hangs, abx also exits 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate G

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign of a challenge and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: When a JavaScript dialog hangs, abx also exits 3, with `page not responding`, and you close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


---

# P3
Context: the title, opening paragraph and one-line purpose statement of the abx product brief. Readers: someone new to the project.

## SOURCE

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate A

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate B

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac, moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate C

abx: a browser your agent uses the way you would

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

You ask an AI agent a question, and the answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, and payments.


## P3 candidate D

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings and payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate E

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key and scrolls with the wheel. Then it reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web for you in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate F

abx: a browser your agent uses the way you would

You ask an AI agent a question that a website can answer. The agent opens its own visible Chrome on your Mac. There it moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, and payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate G

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, and payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


---

# P4
Context: opening summary of a design review of the "factory" (AI agents that build abx by working GitHub issues). The owner is one human. Readers: the owner deciding what to change.

## SOURCE

1. The inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate,
   independent learning reviewer) is right and is the part that produced the 40 merges. Keep it.
2. The outer shape is wrong: one long conversation is the only holder of loop state, and one Workflow call is
   the unit of a whole loop with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. The pattern is **stateless shifts over a durable ledger**: an orchestrator session lives for one batch, boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Crash recovery is **re-plan from durable state**, not Workflow resume. Resume stays as a same-session
   optimisation only.
5. The biggest throughput fact nobody has acted on: in loop 4, lane A ran 307 agents for 101.2 agent-hours and
   lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That is why the
   run was long enough to meet a weekly limit.


## P4 candidate A

1. Keep the inner shape: the issue → coder → verifier rounds → reviewer rounds → gatekeeper chain, with raw evidence, a mechanical gate and an independent learning reviewer. It is right, and it produced the 40 merges.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong. One long conversation alone holds loop state, and one Workflow call runs a whole loop, with all bookkeeping at the end.
3. Run **stateless shifts over a durable ledger**. Each orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. To recover from a crash, **re-plan from durable state**. Keep Workflow resume only as a same-session optimisation.
5. Nobody has acted on the biggest throughput fact: in loop 4, the "two lanes" were one serial queue. One lane (A) ran 307 agents for 101.2 agent-hours. The other lane (B) ran 39 agents and went idle at hour 5.3 of 103. The serial queue made the run long enough to meet a weekly limit.


## P4 candidate B

1. The inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate,
   independent learning reviewer) is right and is the part that produced the 40 merges. Keep it.
2. The outer shape is wrong: one long conversation is the only holder of loop state, and one Workflow call is
   the unit of a whole loop with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. The pattern is **stateless shifts over a durable ledger**: an orchestrator session lives for one batch, boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Crash recovery is **re-plan from durable state**, not Workflow resume. Resume stays as a same-session
   optimisation only.
5. The biggest throughput fact nobody has acted on: in loop 4, lane A ran 307 agents for 101.2 agent-hours and
   lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That is why the
   run was long enough to meet a weekly limit.


## P4 candidate C

1. Keep the inner shape. An issue goes to a coder, then through verifier rounds and reviewer rounds to a gatekeeper, with raw evidence, a mechanical gate and an independent learning reviewer. This shape is right, and it produced the 40 merges.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong in two ways: one long conversation is the only place that holds loop state, and a whole loop runs as one Workflow call, with all the bookkeeping at the end.
3. Each orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops. The pattern is **stateless shifts over a durable ledger**.
4. To recover from a crash, **re-plan from durable state**. Keep Workflow resume only as an optimisation within the same session.
5. The "two lanes" in loop 4 were one serial queue. Lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. That is why the run lasted long enough to hit a weekly limit. This is the biggest throughput fact, and nobody has acted on it.


## P4 candidate D

1. Keep the inner shape: issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a
   mechanical gate and an independent learning reviewer. It is right, and it produced the 40 merges.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong. One long conversation alone holds loop state,
   and one Workflow call runs a whole loop, with all bookkeeping at the end.
3. Run them as **stateless shifts over a durable ledger**. Each orchestrator session lives for one batch. It boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. To recover from a crash, **re-plan from durable state**. Workflow resume stays only as a same-session
   optimisation.
5. Nobody has acted on the biggest throughput fact: the "two lanes" were one serial queue. In loop 4, one lane (A)
   ran 307 agents for 101.2 agent-hours, while the other (B) ran 39 agents and went idle at hour 5.3 of 103. The
   serial queue made the run long enough to meet a weekly limit.


## P4 candidate E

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


## P4 candidate F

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


## P4 candidate G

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


---

# P5
Context: a later review of that first factory proposal, listing what it should change. "It" is the first proposal; "the docs" are the Claude Code documentation. Readers: the owner.

## SOURCE

### Review of the first factory proposal: what to change

- **The runner.** It treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. It also missed the 10-minute `-p` wait cap.

- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. One home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** it said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate A

### Review of the first factory proposal: what to change

- **Change the runner plan.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: an interactive shift pauses, and the headless runner fails. The proposal also missed the 10-minute `-p` wait cap.

- **Record less.** Cut the event kinds from five to two. Phase and shift-start can be derived from existing artifacts.

- **Move owed decisions** from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Define done as merged.** The ledger PR closes the loop issue.

- **Make budget and intake charter fields.** The first proposal had them as optional extras.

- **Fix a wrong claim about compaction.** The first proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.


## P5 candidate B

### Review of the first factory proposal: what to change

- **The runner.** It treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. It also missed the 10-minute `-p` wait cap.

- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. One home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** it said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate C

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: interactive pauses and headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues, so they have one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Move them from optional extras to charter fields.

- **Correction.** The first proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.


## P5 candidate D

### Review of the first factory proposal: what to change

- **Runner.** The first proposal treated the headless runner as the goal and interactive shifts as the starting point. For limits, the docs reverse that: an interactive session pauses, and a headless one fails. The proposal also missed the 10-minute `-p` wait cap.

- **Record less.** Two event kinds replace five. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** become charter fields instead of optional extras.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate E

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: an interactive session pauses and a headless one fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Reduce the five event kinds to two. Phase and shift-start can be derived from existing artifacts.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** become charter fields. They were optional extras.

- **Correction:** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md as re-read, so the hook carries the job of loading AGENTS.md.


## P5 candidate F

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the Claude Code docs reverse that order: at a limit, an interactive session pauses and a headless run fails. The proposal also missed the 10-minute wait cap on `-p`.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that exist.

- Move **owed decisions** from `handoff.open_decisions` to inbox issues. They get one home, and you can read it.

- **Done means merged.** The ledger PR closes the loop issue.

- Move **budget and intake** out of the optional extras and into the charter fields.

- **Correction:** The proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.


## P5 candidate G

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. The docs reverse that order where limits are concerned: an interactive session pauses at a limit and a headless one fails. The proposal also missed the 10-minute `-p` wait cap.

- **Record less.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues, so they have one home that you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Move them from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


---

# P6
Context: from the factory proposal, the rule for where loop state lives and why the loop record is a GitHub issue. Readers: the owner and engineers.

## SOURCE

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why a GitHub issue for the loop record rather than a file in the repo: a file on `main` needs a PR per update
and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk
is what just failed. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list,
the log is append-only so there is nothing to merge, and the owner can read it from a phone. Alternative if you
prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second
worktree and buys little.


## P6 candidate A

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list. The log is append-only, so there is nothing to merge. The owner can read it from a phone.

A file in the repo was the other candidate. A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk just failed.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only. It costs a second worktree and gains little.


## P6 candidate B

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record goes in a GitHub issue, and a file in the repo was the other option. A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk just failed.

For the issue, `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list. Its log is append-only, so there is nothing to merge, and the owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch that holds one JSON file and takes plain pushes only. It costs a second worktree and buys little.


## P6 candidate C

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a
scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue rather than a file in the repo. A file on `main` needs a PR per update and a clean
main checkout, and the skill doesn't authorise a direct push to main. A file on local disk is what just failed.
`gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list. The issue log is
append-only, so there is nothing to merge, and the owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only.
It costs a second worktree and gains little.


## P6 candidate D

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


## P6 candidate E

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


## P6 candidate F

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why a GitHub issue for the loop record rather than a file in the repo: a file on `main` needs a PR per update
and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk
is what just failed. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list,
the log is append-only so there is nothing to merge, and the owner can read it from a phone. Alternative if you
prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second
worktree and buys little.


## P6 candidate G

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

Why the loop record is a GitHub issue:

- A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch holding one JSON file, updated with plain pushes only. It costs a second worktree and buys little.


---

# P7
Context: the status paragraph at the top of an agent-written merge report for one abx change (a pacing wait that is too long is now refused). Readers: the project owner, checking whether the merge was sound.

## SOURCE

Status at merge (head 46bd009, the merge of origin/main 53960da): **merged under the "at the cap" branch of the merge
rule.** No blocking finding and no failed check is open. The last verifier round (rvf1, round 3) passed, and the last
review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop used
both of its reviewer rounds, so RR1 and the open nits are deferred to #256 (see "Deferred"), not sent to another fix wave.
RR3 (this report lacked the last two rounds) is closed: the Gates section below is a fresh `report.py` run.


## P7 candidate A

Status at merge: **merged under the "at the cap" branch of the merge rule.** The head at merge was commit 46bd009, the merge of origin/main 53960da. No blocking finding or failed check is open.

The last verifier round (round 3, rvf1) passed. The last review round (r2) passed with fixes: 0 blocking findings, one should-fix (RR1) and two nits (RR2, RR3).

The review loop used both of its reviewer rounds. So the should-fix finding and the open nits are deferred to a follow-up issue (#256, see "Deferred"). No further fix wave ran for them.

The nit about this report lacking the last two rounds is closed (RR3). The Gates section below comes from a fresh `report.py` run.


## P7 candidate B

**Merged under the "at the cap" branch of the merge rule.** At merge, the head was 46bd009, the merge of origin/main
53960da. No blocking finding and no failed check is open.

The last verifier round (rvf1, round 3) passed. The last review round (r2) passed with fixes and found 0 blocking
findings, one should-fix (RR1) and two nits (RR2, RR3). Because the review loop used both of its reviewer rounds, the
should-fix (RR1) and the open nits are deferred (#256, see "Deferred"). They were not sent to another fix wave.

The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below comes from a fresh
`report.py` run.


## P7 candidate C

Status at merge (head 46bd009, the merge of origin/main 53960da): **merged under the "at the cap" branch of the merge
rule.** No blocking finding and no failed check is open. The last verifier round (rvf1, round 3) passed, and the last
review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop used
both of its reviewer rounds, so RR1 and the open nits are deferred to #256 (see "Deferred"), not sent to another fix wave.
RR3 (this report lacked the last two rounds) is closed: the Gates section below is a fresh `report.py` run.


## P7 candidate D

Status at merge: **merged under the "at the cap" branch of the merge rule**, at head 46bd009 (the merge of origin/main 53960da). No blocking finding and no failed check is open.

The last verifier round passed (round 3, rvf1). The last review round passed with fixes (r2): no blocking findings, one should-fix (RR1) and two nits (RR2, RR3). The review loop had used both of its reviewer rounds, so the should-fix and the open nits were deferred to #256 (see "Deferred") without another fix wave. The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below is a fresh `report.py` run.


## P7 candidate E

The change **merged under the "at the cap" branch of the merge rule.** No blocking finding and no failed check is open. At merge, the head was commit 46bd009, the merge of origin/main at 53960da.

The last verifier round (round 3, rvf1) passed. The last review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop had used both of its reviewer rounds. So the should-fix and the open nits are deferred to issue #256 (see "Deferred"). They were not sent to another fix wave.

The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below comes from a fresh `report.py` run.


## P7 candidate F

Status at merge: **merged under the "at the cap" branch of the merge rule.** The head at merge is 46bd009, the merge of
origin/main 53960da. No blocking finding and no failed check is open.

The last verifier round (rvf1, round 3) passed. The last review round (r2) passed with fixes: 0 blocking, one
should-fix (RR1), and two nits (RR2, RR3).

The review loop used both of its reviewer rounds, so the should-fix (RR1) and the open nits are deferred to #256 (see
"Deferred") instead of going to another fix wave. The nit that this report lacked the last two rounds (RR3) is closed:
the Gates section below is a fresh `report.py` run.


## P7 candidate G

Status at merge: **merged under the "at the cap" branch of the merge rule.** The head was 46bd009, the merge of
origin/main 53960da. No blocking finding and no failed check is open.

- The last verifier round (round 3, rvf1) passed.
- The last review round (r2) passed with fixes. It found 0 blocking issues, one should-fix (RR1) and two nits
  (RR2, RR3).

The review loop used both of its reviewer rounds. So the should-fix and the open nits are deferred to #256 (see
"Deferred") instead of going to another fix wave. The nit that this report lacked the last two rounds (RR3) is
closed: the Gates section below is a fresh `report.py` run.


---

# P8
Context: the "Deferred" section of an agent-written merge report for an abx change (`abx back` closes an adopted tab and returns to its opener). Readers: the project owner, deciding what follow-up work remains.

## SOURCE

## Deferred

Follow-up issue **#146** (Follow-up to #106):
- verifier r2 / C106-rf1-1: after the user picks "Leave" (or a slow close) the agent's state still names the closed
  tab, so the next command opens a fresh agent window instead of the opener;
- R106-1 (nit): `cmd_back` reads history before the pacer wait;
- R106-2 (nit): leftover visibility scaffolding in `test_back_close.py`.

R106-3 (stale DECISIONS.md heading) was fixed before merge. Also filed: #145 (`back` in the agent window lands on
`about:blank`; pre-existing, not changed by this PR).


## P8 candidate A

### Deferred

These items moved to follow-up issue **#146** (Follow-up to #106):

- After the user picks "Leave", or after a slow close, the agent's state still names the closed tab. The next command
  then opens a fresh agent window instead of the opener (verifier r2 / C106-rf1-1).
- `cmd_back` reads history before the pacer wait (nit, R106-1).
- Leftover visibility scaffolding remains in `test_back_close.py` (nit, R106-2).

A stale DECISIONS.md heading (R106-3) was fixed before merge.

Also filed as a separate issue (#145): `back` in the agent window lands on `about:blank`. The behaviour is
pre-existing, and this PR doesn't change it.


## P8 candidate B

## Deferred

Moved to a follow-up issue, #146 (Follow-up to #106):

- After the user picks "Leave", or after a slow close, the agent's state still names the closed tab. The next command then opens a fresh agent window instead of the opener (verifier r2, C106-rf1-1).
- `cmd_back` reads history before the pacer wait (nit, R106-1).
- `test_back_close.py` still has leftover visibility scaffolding (nit, R106-2).

The stale heading in `DECISIONS.md` was fixed before merge (R106-3).

A separate issue was also filed (#145): `back` in the agent window lands on `about:blank`. That bug is pre-existing, and this PR doesn't change it.


## P8 candidate C

## Deferred

Deferred to follow-up issue **#146** (Follow-up to #106):

- Verifier finding (verifier r2 / C106-rf1-1): after the user picks "Leave", or after a slow close, the agent's state
  still names the closed tab. So the next command opens a fresh agent window instead of the opener.
- Nit (R106-1): `cmd_back` reads history before the pacer wait.
- Nit (R106-2): `test_back_close.py` has leftover visibility scaffolding.

The stale `DECISIONS.md` heading (R106-3) was fixed before merge.

Also filed as #145: `back` in the agent window lands on `about:blank`. That behaviour is pre-existing, and this PR
doesn't change it.


## P8 candidate D

## Deferred

Follow-up issue **#146** (Follow-up to #106):
- verifier r2 / C106-rf1-1: after the user picks "Leave" (or a slow close) the agent's state still names the closed
  tab, so the next command opens a fresh agent window instead of the opener;
- R106-1 (nit): `cmd_back` reads history before the pacer wait;
- R106-2 (nit): leftover visibility scaffolding in `test_back_close.py`.

R106-3 (stale DECISIONS.md heading) was fixed before merge. Also filed: #145 (`back` in the agent window lands on
`about:blank`; pre-existing, not changed by this PR).


## P8 candidate E

## Deferred

Deferred to follow-up issue **#146** (Follow-up to #106):

- After the user picks "Leave", or after a slow close, the agent's state still names the closed tab. The next
  command then opens a fresh agent window instead of the opener. (verifier r2 / C106-rf1-1)
- Nit: `cmd_back` reads history before the pacer wait. (R106-1)
- Nit: `test_back_close.py` still has leftover visibility scaffolding. (R106-2)

The stale DECISIONS.md heading (R106-3) was fixed before merge.

Also filed: `back` in the agent window lands on `about:blank` (#145). The behaviour is pre-existing, and this PR
did not change it.


## P8 candidate F

## Deferred

These findings moved to a follow-up issue (#146, "Follow-up to #106"):

- After the user picks "Leave", or after a slow close, the agent's state still names the closed tab. The next command should go to the opener, but it opens a fresh agent window (verifier round 2, C106-rf1-1).
- `cmd_back` reads history before the pacer wait (nit, R106-1).
- Leftover visibility scaffolding remains in `test_back_close.py` (nit, R106-2).

A stale heading in `DECISIONS.md` (R106-3) was fixed before merge.

Also filed separately (#145): `back` in the agent window lands on `about:blank`. That behaviour is pre-existing, and this PR did not change it.


## P8 candidate G

## Deferred

Moved to follow-up issue **#146** (Follow-up to #106):
- After the user picks "Leave" (or after a slow close), the agent's state still names the closed tab, so the next command opens a fresh agent window instead of the opener. (verifier r2 / C106-rf1-1)
- Nit: `cmd_back` reads history before the pacer wait. (R106-1)
- Nit: `test_back_close.py` has leftover visibility scaffolding. (R106-2)

A stale heading in DECISIONS.md (R106-3) was fixed before merge.

Also filed as #145: `back` in the agent window lands on `about:blank`. This was pre-existing, and this PR does not change it.


---

# P9
Context: the "Decisions made without you" section of an agent-written merge report for an abx change (a rich-text editor with no ARIA role now shows as a textbox line in the page outline). Readers: the project owner, reviewing choices the agents made on their own.

## SOURCE

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed, not only `generic`. A contenteditable heading now shows as `textbox`
  under the same ref.
- A designMode document's root is left out, so that editor gets one line, its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is not
  used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. This only adds hits.
- rf2 withdrew rf1's choice to list the text of a long textarea, input or role=textbox editor. Those render as on main.
- Gatekeeper: the three review nits were deferred to #321 rather than given a fix wave, because none changes behaviour.


## P9 candidate A

These decisions are recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Every role that is not a control is renamed, beyond `generic` alone. A contenteditable heading, for example, now shows as `textbox` under the same ref.
- In a designMode document, the root is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. Matching on the value only adds hits.
- Long textarea, input and role=textbox editors render as on main. An earlier round (rf1) chose to list their text, and a later round (rf2) withdrew that choice.
- The gatekeeper deferred the three review nits to a follow-up issue (#321) without a fix wave, because none of them changes behaviour.


## P9 candidate B

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- The rename covers every role that is not a control, `generic` and all the others. A contenteditable heading now shows as `textbox` under the same ref.
- In a designMode document the root is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is not used for this, because Chrome ignores some wrappers inside editors.
- Search with `--find` also matches a line's value. This only adds hits.
- Listing the text of a long textarea, input or role=textbox editor was dropped: rf1 chose it, and rf2 withdrew it. Those editors render as on main.
- The gatekeeper deferred the three review nits to #321 instead of giving them a fix wave, because none changes behaviour.


## P9 candidate C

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


## P9 candidate D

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


## P9 candidate E

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed, not only `generic`. A contenteditable heading now shows as `textbox`
  under the same ref.
- A designMode document's root is left out, so that editor gets one line, its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is not
  used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. This only adds hits.
- rf2 withdrew rf1's choice to list the text of a long textarea, input or role=textbox editor. Those render as on main.
- Gatekeeper: the three review nits were deferred to #321 rather than given a fix wave, because none changes behaviour.


## P9 candidate F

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


## P9 candidate G

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Every role that is not a control is renamed, `generic` and all others. A contenteditable heading now shows as `textbox` under the same ref.
- The root of a designMode document is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. The extra matching only adds hits.
- A long textarea, input or role=textbox editor renders as on main. An earlier choice to list its text (rf1) was withdrawn later (rf2).
- The gatekeeper deferred the three review nits to issue #321, because none changes behaviour. The nits got no fix wave.
