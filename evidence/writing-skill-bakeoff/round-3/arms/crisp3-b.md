## P1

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

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of the challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: If a JavaScript dialog hangs, abx also exits 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, and payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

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

## P5

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the Claude Code docs reverse that order: at a limit, an interactive session pauses and a headless run fails. The proposal also missed the 10-minute wait cap on `-p`.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that exist.

- Move **owed decisions** from `handoff.open_decisions` to inbox issues. They get one home, and you can read it.

- **Done means merged.** The ledger PR closes the loop issue.

- Move **budget and intake** out of the optional extras and into the charter fields.

- **Correction:** The proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.

## P6

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record goes in a GitHub issue, and a file in the repo was the other option. A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk just failed.

For the issue, `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list. Its log is append-only, so there is nothing to merge, and the owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch that holds one JSON file and takes plain pushes only. It costs a second worktree and buys little.

## P7

Status at merge: **merged under the "at the cap" branch of the merge rule.** The head at merge was commit 46bd009, the merge of origin/main 53960da. No blocking finding or failed check is open.

The last verifier round (round 3, rvf1) passed. The last review round (r2) passed with fixes: 0 blocking findings, one should-fix (RR1) and two nits (RR2, RR3).

The review loop used both of its reviewer rounds. So the should-fix finding and the open nits are deferred to a follow-up issue (#256, see "Deferred"). No further fix wave ran for them.

The nit about this report lacking the last two rounds is closed (RR3). The Gates section below comes from a fresh `report.py` run.

## P8

## Deferred

Moved to a follow-up issue, #146 (Follow-up to #106):

- After the user picks "Leave", or after a slow close, the agent's state still names the closed tab. The next command then opens a fresh agent window instead of the opener (verifier r2, C106-rf1-1).
- `cmd_back` reads history before the pacer wait (nit, R106-1).
- `test_back_close.py` still has leftover visibility scaffolding (nit, R106-2).

The stale heading in `DECISIONS.md` was fixed before merge (R106-3).

A separate issue was also filed (#145): `back` in the agent window lands on `about:blank`. That bug is pre-existing, and this PR doesn't change it.

## P9

These decisions are recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Every role that is not a control is renamed, beyond `generic` alone. A contenteditable heading, for example, now shows as `textbox` under the same ref.
- In a designMode document, the root is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. Matching on the value only adds hits.
- Long textarea, input and role=textbox editors render as on main. An earlier round (rf1) chose to list their text, and a later round (rf2) withdrew that choice.
- The gatekeeper deferred the three review nits to a follow-up issue (#321) without a fix wave, because none of them changes behaviour.
