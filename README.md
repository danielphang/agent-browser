# agent-browser

An agent skill for browsing the web in a real, visible Chrome — the way a person does. You ask in plain English;
the agent drives its own Chrome window (mouse paths, key presses, wheel scrolling, human pacing) while you keep
working, and it gives your keyboard focus back after each command (a tab a page opens after a command returned can
leave the agent window in front until you switch away).

Two pieces:

- **`abx`** — a small Python CLI (`abx/`, one dependency) that drives Chrome over the DevTools protocol directly. No
  Playwright/Puppeteer/patchright: it uses a short CDP allowlist, enforced by a unit test, and none of the methods
  bot detectors look for (`Runtime.enable`, request interception, programmatic scroll/focus, …).
- **The `browser` skill** — `skills/browser/SKILL.md`, the instructions an agent follows: observe → act → verify,
  when to stop and hand off to you, and what it must never do. Harness-neutral; Claude Code picks it up through
  `.claude/skills/browser`, other agents through `AGENTS.md`.

Why it avoids automation "tells", and how each one is tested: `TELLS.md`. Design: `DESIGN-abx.md`. Decisions:
`DECISIONS.md`. How it was built, with evidence for every claim: `REPORT.md` and `evidence/`.

## Quick start

Requirements: macOS, Google Chrome, [uv](https://docs.astral.sh/uv/). **macOS only**: launching Chrome without
taking focus and giving focus back use `open -na`, `lsappinfo`, `lsof` and JXA. On any other OS abx exits 1 with
`error: abx supports macOS only` (on Windows it fails earlier, importing `fcntl`). Linux/Windows support is
tracked in [#24](https://github.com/danielphang/agent-browser/issues/24).

```sh
git clone https://github.com/danielphang/agent-browser && cd agent-browser
uv run --project abx abx open https://example.com/   # starts the agent Chrome (profile ~/.agent-chrome, port 9222)
uv run --project abx abx snapshot
```

Optional: `uv tool install --editable ./abx` puts `abx` on your PATH.

In Claude Code, from this directory:

```
/browser what's on the Baylands tee sheet next Monday?
```

The agent Chrome is a separate profile (`~/.agent-chrome`). It never touches your everyday Chrome. Log into sites
you want the agent to use once, by hand, in that window; the logins persist.

## A tour: things you can ask for

**Look something up on a site**
> `/browser what tee times does Baylands have Saturday morning?`

Opens the home page, clicks through to the booking site (a new tab on another domain), types the date, scrolls
the lazy-loaded list and reads off every time. This flow is proven end to end (`evidence/05-acceptance-r1/`).

**Compare across sites**
> `/browser compare Saturday 8–10am tee times at Baylands and Shoreline`

Each site gets its own agent window (`ABX_AGENT=baylands`, `ABX_AGENT=shoreline`). Different sites don't slow each
other down; agents on the same site take turns, on purpose, so they look like one person.

**Read and summarise**
> `/browser read the pricing page on example.com and tell me what the team plan includes`

Uses `text` for long pages, scrolls until lazy-loaded lists stop growing, screenshots when layout matters.

**Fill in a search, stop before anything that commits**
> `/browser find a table for 4 at <restaurant> on Friday at 7pm`

It picks dates, types queries and applies filters on its own, and **stops to ask** before anything that commits:
book, reserve, buy, pay, add to cart, send, post, delete, or change an account. It never enters personal data or
creates accounts unless you tell it to.

**React to what it sees**
> `/browser check whether the 7:40 slot is still there; if not, give me the nearest one after 8`

Conditional logic is just the agent reasoning over each snapshot. No code.

**Watch something on a schedule** (Claude Code)
> `/loop /browser check Baylands for a Saturday slot before 9am about every 30 minutes (vary it), not overnight, and tell me if one opens`

`/loop` repeats it; the skill browses. Leaving out a fixed interval lets the agent vary each gap — runs at the same
minute every hour and all-night polling look like a bot. The skill's "Recurring checks" rules (jitter, pause overnight,
no more often than every 15–30 minutes) apply either way.

**Hand-offs to you**
Captcha, "checking your browser", access-denied pages, or a JavaScript alert the page opened on its own between
commands (or that a new tab showed while loading): abx exits with code 3 and the agent stops with *"Please solve the check in the 'main' Chrome window, then tell me to continue."* You solve it, say
"continue", and it picks up where it was. It never tries to solve or bypass a challenge.

### Does it "hold the goal"?

Within a conversation, yes: the agent keeps the goal and loops until it's done or stuck (it retries once, tries at
most three different approaches, then reports what it tried with a screenshot). abx itself is stateless apart from
each agent's window, pointer position and last snapshot. So `/browser book me a tee time` will find the slot and go
as far as the confirm screen, then ask you — log in once yourself in the agent window, or say "go ahead and book".
Across conversations: a `/loop` left running in an open Claude Code session keeps going; for checks that must
outlive the session, have a local scheduler (cron or launchd) on this Mac run
`cd /path/to/agent-browser && PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH" claude -p "…" --allowedTools "Bash(uv run --project abx abx *)"`
(the skill loads only from this directory, cron's PATH has neither `claude` nor `uv`, and a headless run cannot
approve abx calls). Not `/schedule`: it starts a cloud agent, which cannot reach the agent Chrome on your machine.

### Using a different Chrome profile

| You want | Works? | How |
|---|---|---|
| A second agent profile (e.g. "work" logins) | yes | `ABX_PROFILE=~/.agent-chrome-work ABX_PORT=9223 ABX_AGENT=work abx …` (abx launches it on first use) |
| A Chrome you started yourself with `--remote-debugging-port=N` | yes | `ABX_PORT=N`, with `ABX_PROFILE` set to that Chrome's `--user-data-dir` (with `ABX_PORT` alone, abx compares that Chrome's profile with `~/.agent-chrome` and warns on a mismatch) |
| Your everyday Chrome, or a profile inside it | no | Chrome 136+ refuses the debugging port on the default data directory ([Chrome's announcement](https://developer.chrome.com/blog/remote-debugging-port)), and abx is designed never to touch it |

To give a second Chrome one name, use a shell function:

```sh
abx-work() { ABX_PROFILE=~/.agent-chrome-work ABX_PORT=9223 ABX_AGENT=work abx "$@"; }
```

Change `ABX_PORT` and `ABX_PROFILE` together and use a different `ABX_AGENT` per Chrome (window state is kept per
agent name in `~/.abx/agents/`). The everyday Chrome's data dir (`~/Library/Application Support/Google/Chrome`, in
any spelling) is a usage error. If a different Chrome already answers on the port (started by hand or for another profile), the command still runs there, and
line 2 of its output is `warning: the Chrome on port N runs profile X, not Y …` (abx reads Chrome's
`--user-data-dir` with `ps`). If the port belongs to a tunnel or port forward (`ssh -L`, `socat`) to a Chrome
elsewhere, abx cannot read that Chrome's profile and prints no warning. abx reaches the port directly, never through a proxy (`http_proxy`, `https_proxy`
or macOS's web proxy), so no `no_proxy` entry is needed. abx launches Chrome only when nothing listens on the port. If another program holds
it, or a Chrome already runs the profile without answering on the port, the command fails at once and names the
pid (`error: port N is in use by another program (pid …)`, `error: Chrome pid P already runs profile X …`). An `ABX_PORT` that is not a number and an empty `ABX_PROFILE` are
usage errors. A relative `ABX_PROFILE` is taken from the directory abx runs in.

### Not supported yet

Password-manager secrets. The agent
says so instead of working around it. Open work is tracked in
[GitHub issues](https://github.com/danielphang/agent-browser/issues).

## Commands (for reference)

| | |
|---|---|
| observe (never paced) | `snapshot [--all] [--max N] [--find TEXT]`, `text [eN] [--max N]` (the page, or one element), `screenshot [path]`, `wait --text\|--gone "<s>" [--timeout S]` (until the text shows, until it has gone), `wait --ref eN --state <state> [--timeout S]` (until the element is enabled, disabled, expanded, collapsed, checked or unchecked) |
| act (paced per site) | `open <url>`, `click <eN \| x,y>`, `hover <eN>`, `drag <eN> --to <eM> \| --by <dx> <dy>` (press, move with the button held, release), `type <eN> "<text>" [--clear] [--settle]`, `select <eN> "<option>"`, `press <key>`, `scroll <down\|up> [px]`, `back` (in a tab a link opened, with no previous page: closes it, back to its opener), `upload <eN> <file>...`; each takes `--dialog accept\|dismiss` (JS dialog it opens; default dismiss) |
| exit codes | `0` ok · `1` action failed · `2` bad usage (Chrome untouched) · `3` hand-off to the user |
| environment | `ABX_AGENT` (main) · `ABX_PORT` (9222) · `ABX_PROFILE` (~/.agent-chrome) · `ABX_HOME` (~/.abx: state, pacing, `runs/<date>/actions.jsonl`) · `ABX_PACE=0` (tests only) · `ABX_MAX_WAIT` (540 s: longest pacing wait an act sleeps) |
| per-site budgets | default 5/10s · 20/1m · 120/10m · 400/1h · 2000/24h acts per site; a full window makes the next act wait (`paced: waiting …s (cap …)`), or, past `ABX_MAX_WAIT`, fail at once with `error: paced: next act on <site> allowed in …s (…); not waiting` and nothing used. Override in `~/.abx/pacing.json`: `"caps": {"*": {"1h": 300}, "<site>": {"24h": 500}}`, `null` = off |

Full reference: `skills/browser/SKILL.md` and the files under `skills/browser/references/` that it names. Per-site
notes the agent keeps: `skills/browser/sites/`.

## Development

```sh
cd abx && uv run pytest -q -n 12                            # unit tests (no Chrome; `node` on PATH)
uv run --project abx python stealth-check/t_abx.py          # integration: throwaway Chrome on 9335 + local probe page
python3 stealth-check/t_skill.py run --skill skills/browser --label after --out DIR   # skill task test (below)
```

The integration test drives a throwaway Chrome against a local page that records what a site's bot script would see
(`stealth-check/www/probe.js`). Its focus checks need an unlocked screen; on a locked screen they report
`NOT-EXERCISED`, which never counts as a pass and does not by itself fail the run (exit 0 when nothing else fails).
The run also fails when it skips a check: each name in the script's `ALL_CHECKS` list that no line reported
gets a `FAIL` line at the end, also on a locked screen.
The last line counts each status, e.g. `SUMMARY: 49 PASS, 0 FAIL, 3 not exercised, 35 INFO; exit 0`.
To run some check functions alone, name them: `--only check_wait_popup,check_drag`. Each prints its lines and then
the seconds it took, and the run adds no `FAIL` lines for the `ALL_CHECKS` names they don't report.
`t_abx.py` uses its web port (`ABX_IT_WEB_PORT`, default 8771) and the nine above it. Before it starts anything, it
exits 2 with `SETUP ERROR` when one of those ports or its CDP port is in use, or when an `--only` name is not a check
function. A run stopped with SIGTERM still stops its Chrome and its probe server.
The script keeps its throwaway profiles and transcripts under `$ABX_IT_BASE` (default: `abx-it/` in the system
temp dir).

The skill task test gives eight tasks on local pages (`stealth-check/www/tasks/`) to fresh `claude -p` agents that
read only the skill, on throwaway Chromes (CDP ports 9340 and up, web ports 8781 and up). `t_skill.py compare`
checks that a second set of runs passes as many tasks as the first, with a median of at most 10% more abx commands
per passed run (the rules from #462). `t_skill.py measure` gives the tokens a clean session spends to load a skill
file. The script's docstring has the details.

Tests run locally: the unit suite on macOS is the gate for every merge. `.github/workflows/test.yml` runs the unit
tests on Ubuntu only when started by hand (`gh workflow run test`); it skips the one test that needs a Mac's everyday
Chrome data dir (`test_profiles.py`). The integration test needs a real Chrome and a display, so
run it locally before merging browser changes.

Changes go through the project's build workflow — `/devel-workflow` in Claude Code
(`dev-skills/devel-workflow/SKILL.md`): intent restated, tests first, coder and an independent verifier, code
review, and an evidence report for every change. Work is sourced from GitHub issues; each issue becomes one PR.

Layout:

```
abx/                 the CLI (abx/abx/*.py) and its unit tests (abx/tests/)
skills/browser/      the shipped skill + per-site notes
stealth-check/       integration test, skill task test, probe page, local test server
dev-skills/          project-only skills (devel-workflow)
evidence/            raw evidence from the build, one folder per stage round; INDEX.md is the ledger
DESIGN-abx.md TELLS.md DECISIONS.md REPORT.md ACCEPTANCE.md WORKFLOW.md
```
