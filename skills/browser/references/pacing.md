# Pacing, backoff, recurring checks, several agents and configuration

## Pacing and budgets

Waits caused by pacing are printed on stderr before they start (`paced: waiting 4.2s`). That is normal; don't work
around it. Each site also has a budget per window: by default at most 5 acts per 10 s, 20 per minute, 120 per
10 min, 400 per hour and 2000 per day. When one is used up, the next act waits and says why
(`paced: waiting 312.0s (cap 120 per 10m on example.com)`). A long task or `/loop` on one site will slow down; that is
intended. Don't spread one site over several agents to get around it. Pacing is always off for localhost.

An act sleeps at most 9 min for pacing: run act commands with a 10-minute timeout (`timeout: 600000` on the Bash
tool), because a wait killed by a timeout still counts against the budget. A longer wait (a cap or a backoff can ask
for hours) is not slept: the act prints
`error: paced: next act on <site> allowed in 3412s (cap 400 per 1h); not waiting` (or `(backoff after HTTP 429/503)`)
and exits 1 at once, having sent nothing and used no budget. Work on another site meanwhile, or tell the user when
this one can be used again; running the act sooner only prints the same error.

`back` counts on the site it goes to, so leaving a site with it does not wait and going to a site does.

## HTTP 429 and 503

If a page answers "too many requests" or "unavailable" (HTTP 429 or 503), the act prints
`backoff: HTTP 429 from <site>; the next act there waits 131s`, and the next act on that site sleeps that long
(2 min, doubling up to 30 min if it happens again: `paced: waiting 131.0s (backoff after HTTP 429/503 on <site>)`). A
block page (exit 3) can carry the same `backoff:` line; the hold still applies after the user clears the check. Don't
retry sooner, with curl or another agent either: an early retry is what gets you blocked.

## Recurring checks (watching a site on a schedule)

Runs at the same minute every hour, and polling all night, are bot signals on their own. When you run, or set up, a
repeated check of a site:

- **Jitter the start.** Never a fixed clock minute (`:00`, `:30`) or an exact interval. Vary each gap by several
  minutes (for example 30 min ± 10). In Claude Code, prefer `/loop` with no interval so you pick each delay yourself;
  with a cron-style scheduler, use odd minutes and change them now and then. Never `/schedule`: it starts a cloud
  agent, which cannot reach the agent Chrome on the user's machine.
- **No more often than every 15–30 minutes** per site, and one pass per run: open, read what you need, stop.
- **Back off when nothing changes.** After each run with no news, lengthen the next gap (for example ×1.5, up to
  about 2 hours); go back to the base interval only when something changed or the user asks. If the user named an
  interval ("every 30 minutes"), keep it (jittered) instead of backing off; the overnight pause still applies.
- **Pause overnight** (roughly 23:00–07:00 the user's local time) unless the user asked for overnight checks.
- **Stop when the goal is met** (the slot appeared, the price dropped) or the deadline passed, and tell the user.

## Several agents at once

Each agent needs its own window: set `ABX_AGENT=<name>` on every command (`ABX_AGENT=golf abx snapshot`). abx
remembers each agent's window between commands. Use one agent per site: agents on the same site share its pacing
(they take turns, so both slow down) and look like one busy user. Commands for the same agent name run one at a
time. The default name is `main`.

## Configuration (environment)

`ABX_AGENT` (window name, default `main`) · `ABX_PORT` (9222) · `ABX_PROFILE` (`~/.agent-chrome`) · `ABX_HOME`
(`~/.abx`: agent state, pacing, logs in `runs/<date>/actions.jsonl`, error screenshots) · `ABX_PACE=0` disables
pacing (tests only) · `ABX_MAX_WAIT` (540: the longest pacing wait, in seconds, an act sleeps; a longer one is
refused as above. If your command timeout is under 10 min, set it a minute below that). The user may change the
per-site budgets in `~/.abx/pacing.json` under `"caps"` (`{"*": {"1h": 300}, "example.com": {"24h": 500}}`; `null`
turns a window off). Don't raise them yourself.

Never point abx at the user's everyday Chrome profile; abx refuses it.

To put `abx` on PATH permanently (ask the user first): `uv tool install --editable "<root>/abx"`.
