# #163 Half an emoji in page text or title crashes abx's output

**Goal.** A page can cut a string between the two halves of an emoji (`s.slice(0, s.length - 1) + '…'`). That
leaves a lone UTF-16 surrogate, which CDP sends as `\ud83d` and `json.loads` keeps. `cli.main` prints its lines
with stdout's strict UTF-8 encoder, so the print raises `UnicodeEncodeError` after the command already ran. The
agent gets a traceback instead of `ok`/`error:`, exit 1, and no `actions.jsonl` row, and may retry an act that
already happened. When this is done, every abx command on such a page prints `ok` (or `error: …`) on line 1,
exits with its real code and logs one row.

**Smallest change.** Encode what UTF-8 cannot represent as a backslash escape (`\ud83d`) at the one place abx
prints its lines (`cli.main`). The lone surrogate is legitimate page state (JS strings are UTF-16), so the fix
goes where the code broke, not upstream. Do not reorder the log row and the print: once the print cannot raise
on encoding, the order changes nothing for this bug.

**Out of scope.** Other stdout failures (closed pipe, EPIPE); non-UTF-8 terminals; rendering choice beyond
"does not crash, rest of the line still shown"; any CDP method or input behaviour.

**Done when / proof.**
- Unit: `abx/tests/test_output.py` drives `cli.main(["text"])` against a fake Chrome websocket whose page text ends
  in `\ud83d…`: exit 0, line 1 `ok`, the text line shown, one `("text", "ok")` row. Red on main
  (`UnicodeEncodeError` at `cli.py:692`), green on the branch.
- Integration (`stealth-check/t_abx.py`, local `www/cutemoji.html`, throwaway Chrome on 9335): with the cut in the
  page text (`?tag=cutbody`) and in `document.title` (`?tag=cuttitle`), `open`, `snapshot`, `text` and `click`
  each print `ok` on line 1, exit 0, add one row each to `actions.jsonl`, and the click lands once (probe).
  Checks 104 and 105 fail on main and pass on the branch.

**Tier.** small (one function in `cli.py`, no CDP method, no input or stealth behaviour).
