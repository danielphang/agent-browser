# #462: cut skills/browser/SKILL.md to about 2,000 words, with a task test fixed before the cut

**Goal.** `skills/browser/SKILL.md` keeps what an agent needs on every task: setup, the observe-act-verify loop, the
output and exit-code table, one line per command, and the rules. The rest moves into files under
`skills/browser/references/`, and `SKILL.md` names each file by the condition that calls for it ("for a date
field, read …"). Text that repeats what a command's own output or error message says is deleted. An agent that
reads the cut skill does the same local tasks as well as one that reads the current skill, with no more commands.

**Out of scope.** Changes to abx's behaviour, the site notes under `skills/browser/sites/`, and real websites.

**Done when / proof.**
- First commit, before any run or cut: 8 tasks on local pages in `stealth-check/www/tasks/` (a search with a date
  field, a multi-step form, a list that loads on scroll, a JS dialog, an iframe, an upload, a covered click, a
  table read), each with a check a script runs (an event the page posts to the probe server's log, and the
  agent's answer line), and a runner, `stealth-check/t_skill.py`, that gives a fresh `claude -p` agent only the
  skill and the task, on a throwaway Chrome. A unit test fails while `SKILL.md` has more than 2,200 words.
- Every task runs 3 times on the current skill and 3 times on the cut skill, with the same model (sonnet) and
  runner; each run records pass or fail, the abx commands and the tokens.
- No task that passed 3 of 3 before passes fewer than 2 of 3 after, and total passes after are no lower than
  before.
- The median number of abx commands per passed task is at most 10% higher after.
- `SKILL.md` has at most 2,200 words and loads in at most 5,000 tokens, measured the way the 17,065 figure was:
  a clean `claude -p --model sonnet --setting-sources "" --tools "" --system-prompt "Reply ok."` call given
  "Reply with the word ok." plus the file, minus the same call without the file.
- Full unit suite green; the tests-untouched diff after the tests commit.

If either of the first two task criteria fails, put back the text whose absence caused it and run again (at most
two such rounds); if it still fails, leave the PR as a draft with the numbers.

**Precondition not met.** The issue asks to run after #460, #461 and "the page-text rule" merge. #460 and #461 have
merged. The page-text rule is a drafted issue that has not been filed, so the cut leaves room for it under 2,200
words.

**Tier.** standard: the skill text that every agent reads, a new test harness and eight test pages, no abx code, no
new CDP method, nothing persisted, easy to undo. The kickoff gives the tests to the coder; they are committed
before any run.
