headRefOid=70c4ab30da986acdf6be302f892a47c579ab1c13 isDraft=false
---body---
Closes #116

## Why
To read one region of a long page, an agent raised `text --max` to 40000 (~/.abx/runs/2026-12-03/actions.jsonl,
rows 31 and 33). `abx text <ref>` prints only that element's visible text, so the default cap is enough.

## What changed
- `abx text <ref>` (`e12`, or `f2e5` in an iframe) prints the visible text of that element and everything inside
  it, open shadow roots included, capped by `--max`. A hidden element prints no text; a StaticText ref prints its
  own line.
- The page's text reader becomes `SUBTREE_TEXT_JS`, a function of its root (`abx/abx/page.py`). `TEXT_JS` calls it on
  the document, so plain `text` and `wait --text` read the page as before.
- The ref is checked after the read: a load before or during it gives `error: stale ref, run snapshot` and no text.
- A node the page removed gives the same error. Chrome resolves its backend id until it collects the node, so the
  reader returns null for a node that is not `isConnected` (fix wave rf1).
- Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, `DECISIONS.md`.

## Scope
No new CDP method: the read goes through `Tab.call` (`DOM.resolveNode`, `Runtime.callFunctionOn`), already on the
allowlist. Frames inside the element are not read.

## Tradeoffs
Decisions made without you (recorded in `DECISIONS.md`, two #116 entries): a hidden element prints no text with exit
0; an iframe inside the element is left out; the ref is checked once, after the read; the reader skips the
`isConnected` test on the document.

## Blast Radius
`text` and `wait --text` now evaluate `(SUBTREE_TEXT_JS).call(document)`; the full integration run covers both.

## Verification
- New unit tests red before the change (8 of 8), green after; unit suite 1403 passed.
- Full integration on the removed-node fix (`c185fdcd`), the code under review: `SUMMARY: 313 PASS, 0 FAIL, 20 not
  exercised` (locked screen); all three `text <ref>` checks pass. The first two fail against a plain `innerText` read.
- Fix wave rf1: 8 of 8 reads of a removed element printed `ok` and no text before it, and 24 of 24 give the stale-ref
  error after it; its unit case and integration check fail before and pass after.
- Report: [`evidence/issues/116-text-subtree/REPORT.md`](https://github.com/danielphang/agent-browser/blob/issue/116-text-subtree/evidence/issues/116-text-subtree/REPORT.md)

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU

