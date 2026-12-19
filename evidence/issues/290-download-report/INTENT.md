# #290 A click or open that downloads a file says so: `download: <name> (<state>)`, exit 0

**Goal.** When an act makes Chrome download a file (a link to an attachment, or `abx open` of an attachment URL), abx
prints `download: <suggested file name> (<state>)` and exits 0, so the agent can tell the user a file was saved and
does not retry. Today `click` prints a plain `ok` with the unchanged page, and `open` fails with `error: navigation
failed: net::ERR_ABORTED` (exit 1), the same error SKILL.md gives a dismissed "Leave site?"; each retry saves another
copy. Chrome already sends the data: with Page enabled (every act, `ready_tab`) the session gets
`Page.downloadWillBegin` and `Page.downloadProgress`, and `CDP.events` keeps them.

**Out of scope.** Choosing or changing where Chrome saves files (no `Browser.setDownloadBehavior` or any other new CDP
command; the agent Chrome's own download folder setting applies). Reporting the final on-disk name when Chrome renames
a duplicate (`statement (1).csv`): the events carry only the suggested name. Downloads started by a page in a new tab
or inside an out-of-process iframe (no Page-enabled session sees them). Opening or reading the downloaded file.

**Done when / proof.**
- Unit (`abx/tests/test_download.py`, added in the tests commit, red on main): a fake browser that answers a click or
  an `open` with `Page.downloadWillBegin` + `Page.downloadProgress(completed)` makes `abx click` and `abx open` print
  `download: statement.csv (completed)` and exit 0; `open` answered `net::ERR_ABORTED` with no download still fails.
- Integration (`stealth-check/t_abx.py`, added in the tests commit): with the throwaway profile's download folder set
  inside the run dir (never ~/Downloads), `abx click` on a link to an attachment and `abx open` of that URL each print
  `download: statement.csv (completed)`, exit 0, and exactly one new file appears per command; ~/Downloads gains none.
- SKILL.md says what the line means, where the file goes, and that a download is not retried.
- `test_allowlist.py` lists the two events; TELLS.md and DECISIONS.md record them (no command is sent).

**Tier.** standard (an act's output and `open`'s exit code change; two events join the allowlist, no new command).
Tests first by the coder (this lane has no separate test writer; recorded in the verdict).
