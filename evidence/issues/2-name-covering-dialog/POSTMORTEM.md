# Postmortem: issue #2 (PR #41), abandoned at the loop cap

## What happened
- Round 1 (r1-verifier, gate fail): the cover was misattributed to invisible or first-in-DOM dialogs, and to the
  target's own container.
- Round 2 (r2-verifier, gate fail): the page-wide dialog fallback named an unrelated chat widget (V5) and the target's
  own dialog (V6).
- Round 3 (fresh coder; r3-verifier, gate fail): V5/V6 were fixed. But F1 reproduces the V5 class by another path. When
  the hit node is the target's own full-height ancestor (target is pointer-events:none), the "backdrop" fallback names
  an unrelated cookie dialog. Main correctly said `covered by div`. Evidence: r3-verifier/edge-cases-branch.txt
  (=== penone), r3-verifier/repro_f1.txt.

## Earliest stage at fault
Design (stage 3 / INTENT). The design said "else any dialog on the page" as the last fallback. That names something
that is not under the hit point. It cannot be made reliable from the hit node alone: a backdrop, a loading veil and a
layout wrapper all look the same. Every round narrowed the condition, and each round the verifier found another page
where it fired wrongly.

## What its gate let through
The design and coder gates checked only the happy path (a modal with a sibling backdrop) and the previous verifier's
pages. There was no negative matrix: hit holds target, non-modal dialogs present, non-backdrop full-viewport overlays,
layout scrollbars.

## Rule that would have stopped it
A heuristic that reports something not under the hit point must have, before any code, a negative-case matrix of
"must stay at the old message" pages: hit holds target, unrelated non-modal dialog, loading veil, scrollbar. The matrix
must be committed as red tests with the positive case. Otherwise, the fallback should be dropped in favour of
"only name what is at the hit point or its ancestors".

## Suggested next attempt
Keep the hit-point/ancestor naming, which was proven in rounds 2-3. Limit the page-wide fallback to aria-modal=true /
modal `<dialog>` nodes and only when the hit node does not hold the target (F1 fix), and use clientWidth/clientHeight
(F3). Or drop the fallback entirely. Start from r3-verifier/pages/*.html as the regression set.
