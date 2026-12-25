# Review tries, round 7

Each try is one version of the review step, run on the same saved F drafts (runs r1 to r4) and judged in fresh
packets beside them. `arm-text/review-vN.txt` holds each exact instruction.

## Try 1: `review-v1.txt`

Round 6's review instruction with the six one-line rules, unchanged.

Result: fails rule (a) on both models (+0.078 on Fable, +0.109 on Opus, against the +0.25 needed). Rules (b), (c)
and (d) pass. The F drafts already score 4.81 and 4.75 on D7, so the room is on D3 (4.25 and 4.09). The judges' D3
notes on the reviewed drafts name long sentences that carry several ideas (25 of the 46 notes with D3 below 5), bare issue
numbers in the reply to the owner, and phrases copied from the commit messages ("a cover is named as on main").

## Try 2: `review-v2.txt`

Changes, all aimed at D3:

- The reviewer carries the whole flat-line rules file in place of the six lines. That file has the voice rules
  (one idea per sentence, actor first) and the four protect rules.
- Five added lines: a 30-word limit per sentence with lists for three or more items, one idea per sentence without
  uniform short sentences, a plain description before each ID, plain rewording of copied phrases, and no change
  to a sentence that is already clear.
- The call gets `check.py`'s hit list for the F draft, in round 5's format.

Result: fails rule (a) on both models (+0.062 on Fable, +0.140 on Opus). Rules (b), (c) and (d) pass. D3 rose on
Opus (4.03 to 4.38) and D7 did not rise on either model (4.28 to 4.34, and 4.50 to 4.44). The judges' notes on the
reviewed drafts name what the added lines produced: runs of short sentences ("slightly staccato", 12 notes of 64), nested
lists that split one sentence into fragments (8 notes), a point said twice (6 notes) and wording about the task
itself ("the saved output given here", 3 notes). The same F drafts scored 4.531 and 4.422 in try 1's packets and
4.219 and 4.266 in this try's, so the judges of a packet move the level more than the review moves it.

## Try 3: `review-v3.txt`

Changes:

- Back to the six lines, which kept D7 near 5 in try 1. The whole rules file and the "one idea per sentence" line
  are out.
- The instruction asks for the smallest change: keep the draft's structure, headings and lists.
- Four narrow lines from the judges' notes: split only a sentence over 30 words and add no nested list, put a plain
  description before each ID, say each point once, and do not mention the writing task.
- The call still gets `check.py`'s hit list.

Result: fails rule (a) on both models (+0.141 on Fable, +0.093 on Opus). Rules (b), (c) and (d) pass.

## Stop after try 3

The three tries and the first unit cost $31.81 of the $45 budget. A fourth try costs about $8 and a confirmation
about $8, so a fourth try could not be confirmed inside the budget. No try passed, so no confirmation ran and
`tasks-heldout.md` is unused.

## Try 4: `review-v1.txt` on fresh drafts, under a revised rule

The coordinator judged rule (a) badly posed and fixed a revised rule before any try-4 call: (p) paired preference,
reviewed draft wins minus first draft wins of 24 judgments at least 6, (c2) rubric gate fails at most F's, (b) and
(d) as before. The review version is try 1's, chosen before the fresh data because it is the simplest and had the
fewest gate fails. The drafts are 2 new F runs per model on the four tasks and 2 on the two held-out tasks.

Result: Fable passes ((p) +6, gate fails 1 against 5, counts 6 against 16, 2.09 times the tokens). Opus fails (p)
with +3 and passes the other three (1 against 4, 10 against 25, 2.10). The claim is not proven under the revised
rule. No further try runs without the coordinator.
