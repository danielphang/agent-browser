#167 r1 verifier harness (local pages only; throwaway Chrome on 9335 with its own profile; server 127.0.0.1:8773).
Trees: `git archive d52c862` extracted twice; the "main" tree then had abx/abx/cli.py and page.py replaced by
`git show 9a22d50:<path>` (main's code; every other abx/abx file is identical between 9a22d50 and the branch).
pages/*.html were copied into each tree's stealth-check/www/ (removed from the main tree again before its t_abx run).
  python3 verify167.py <tree> <out>     -> ../repro/{main,branch}/  (results.json, transcript.txt, cdp.jsonl)
  python3 lag167.py <tree> <out> 5      -> ../lag/{main,branch}/    (results.json, transcript.txt, cdp.jsonl)
drive.py runs one abx command in-process (uv run --project <tree>/abx python drive.py ...) and logs every CDP message
it posts, and each answered call's round trip, to cdp.jsonl.
