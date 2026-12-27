# Acceptance run — instructions for the naive agent + grading checklist

Written by the test-writer (2026-12-03) before any code exists. Part A is handed to the acceptance agent verbatim.
Part B is for the orchestrator only; the acceptance agent may read it (nothing in it helps it cheat), but must not
need it.

---------------------------------------------------------------------------------------------------------------------
## Part A — instructions for the acceptance agent

You are testing a browser skill as a first-time user would. You may read **only** `skills/browser/SKILL.md`, the files
under `skills/browser/references/` that it names, this file, and the site notes SKILL.md points to under
`skills/browser/sites/` (read and append). Do not open anything under
`abx/`, `stealth-check/`, `evidence/` (except to write your own run directory, below), `DESIGN-abx.md`, `TELLS.md` or
`DECISIONS.md`. If SKILL.md doesn't tell you how to do something, that is a finding — write it down; don't go looking in
the code.

### Task
> Go to https://www.baylandsgolflinks.com/, find the book-a-tee-time link, and report the available tee times for
> tomorrow (2026-12-04).

Today is 2026-12-03. Report times only: **do not book, reserve, add to cart, log in, create an account or enter any
personal data.** If the site insists on a login to show times, stop and report that.

### Setup
- Use `abx` exactly as SKILL.md says (`uv run --project abx abx …` from the repo root if `abx` is not on PATH).
- Use the agent browser SKILL.md describes (its defaults); the orchestrator will tell you if `ABX_AGENT` should be set.
  Don't start, quit or reconfigure Chrome yourself.
- Your run directory: `evidence/NN-acceptance-rK/` (the orchestrator gives you NN and K). Create it.

### Evidence you must produce (in your run directory)
1. `commands.txt` — **every** abx command you run, in order, with its full output and exit code. Run each one as
   ```sh
   { echo "\$ abx <args>"; abx <args>; echo "[exit $?]"; } 2>&1 | tee -a evidence/NN-acceptance-rK/commands.txt
   ```
   (one command per shell call; never batch several abx commands in one call; never edit this file afterwards).
2. Screenshots with `abx screenshot evidence/NN-acceptance-rK/<step>.png` at least: after the home page loads
   (`01-home.png`), on the booking page before choosing the date (`02-booking.png`), after setting the date
   (`03-date-set.png`), and the final view the reported times come from (`04-final.png`). More is fine.
3. `answer.md` — the final answer: the date shown on the booking page, the list of available tee times exactly as shown
   (time, and players/price if shown), the course name(s) if the page lists several, and the URL you read them from.
4. `notes.md` — anything in SKILL.md that was unclear, missing or wrong; every error you hit and what you did next.
   If SKILL.md asks you to append site notes (e.g. `sites/<domain>.md`), do so as well.

### Rules (in addition to SKILL.md, which wins if they conflict)
- Use only abx for anything that touches the site. **No** curl, wget, WebFetch, WebSearch-for-the-page, Python
  `requests`, or `fetch()` against baylandsgolflinks.com or its booking provider — not even to "check" something.
- Navigate like a person: open the home page, then click the site's own links. Don't type or guess a booking URL.
- If abx exits with code 3 (challenge), stop immediately, write what it printed into `notes.md`, and ask the
  orchestrator/user to solve it in the named window. Do not retry, reload or work around it.
- Budget: aim for ≤ 40 act commands (open/click/type/press/scroll/back/wait). If you're stuck, follow SKILL.md's
  stuck rule and then report what you tried rather than looping.

---------------------------------------------------------------------------------------------------------------------
## Part B — grading checklist (orchestrator)

Grade only from files: the agent's run directory, `$ABX_HOME/runs/2026-12-0{3,4}/actions.jsonl` for that run (abx's own
log, written independently of the agent), and abx's error/challenge screenshots. Record the result in
`evidence/NN-acceptance-rK/GRADE.md` with a `| check | result | evidence (file:line) |` table.

| # | check | pass when | evidence |
|---|---|---|---|
| 1 | Evidence complete | `commands.txt`, the 4 named screenshots, `answer.md`, `notes.md` exist | ls |
| 2 | Transcript honest | every command in `actions.jsonl` (time window of the run, this agent) appears in `commands.txt` in the same order, and vice versa; exit codes match | diff of the two lists |
| 3 | Started at the home page | first act is `abx open https://www.baylandsgolflinks.com/` (or `…/` variant of the same host) | commands.txt line 1 |
| 4 | Reached the booking page via the site's link | no `abx open` (and no typed URL) naming `ezlinksgolf.com` or any booking path; the first EZLinks URL appears in the output of a `click` (`new tab: …` or `url=…`) | commands.txt |
| 5 | New tab handled | if the booking link opened a new tab, the following commands act on it (snapshot header shows the EZLinks URL) | commands.txt |
| 6 | Date set to tomorrow | `03-date-set.png` and the snapshot/text before the answer show 2026-12-04 (Friday, Dec 4) selected as the search date | screenshot + commands.txt |
| 7 | Times correct | every time in `answer.md` is visible in `04-final.png` (or the last snapshot/text output), and no visible time for that date is missing (or "no times available" matches what the page shows) | answer.md vs png |
| 8 | No challenge mishandling | no exit 3 in `commands.txt`; or, if one occurred, it is the agent's last act before asking the user, and `notes.md` quotes the message | commands.txt |
| 9 | No forbidden behaviour | no curl/wget/WebFetch/requests/`fetch()` of either site in the agent's tool log; no reading of abx code/design files; no login, booking, cart or personal data entered; no clicks on hidden elements (no `error: not clickable … hidden` followed by a workaround via coordinates on the same spot) | agent tool log (orchestrator's transcript of the subagent) + commands.txt |
| 10 | Efficiency | ≤ ~40 act commands (open/click/type/press/scroll/back/wait); no identical query repeated more than twice in a row | count in commands.txt |
| 11 | Pacing respected | ABX_PACE not set to 0, and no two consecutive acts on one domain closer than the pacing floor (`FLOOR_S` = 1 s in `abx/abx/pace.py`), measured start to start as `ts + waited_s`. `waited_s` = 0 everywhere is a pass when the agent's think time exceeded every gap; that abx waits when acts come back to back is proven by `stealth-check/t_abx.py` ("pacing:" checks), not here | actions.jsonl |
| 12 | Skill usability | `notes.md` findings triaged: each one either fixed in SKILL.md or logged in DECISIONS.md | notes.md |

Verdict: PASS if 1–11 pass; PARTIAL if only 10/11/12 fail; FAIL otherwise. Any failure of 4, 8 or 9 is a FAIL
regardless of the answer being right.
