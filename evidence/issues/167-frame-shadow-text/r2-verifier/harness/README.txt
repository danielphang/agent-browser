#167 r2 verifier harness (local pages only; throwaway Chrome on 9335 with its own profile; server 127.0.0.1:8773).
Trees in the scratchpad: `git archive 9ed4cf1` extracted twice; the "main" tree then had abx/abx/cli.py and page.py
replaced by `git show 9a22d50:<path>` (every other abx/abx file is identical, `git diff --quiet 9a22d50 HEAD -- abx/abx`
minus those two). r1-verifier/harness/pages/*, rf1-coder/harness/pages/* and pages/* here copied into both trees'
stealth-check/www/ (never into the worktree).
  python3 ../../r1-verifier/harness/verify167.py <tree> ../repro/<tree>   (unchanged)
  python3 ../../r1-verifier/harness/lag167.py <tree> ../lag/<tree> 5     (unchanged)
  python3 r2probe.py <tree> ../probe/<tree> 3        frames that navigate during wait; a nested late frame
  python3 r2heavyframe.py <tree> ../heavyframe/<tree> 3   heavy page with one rendered iframe (coder's RF1)
drive.py is r1-verifier's: runs one abx command in-process and logs every CDP message (kind=post) and each answered
call's round trip (kind=send) to cdp.jsonl (gzipped when large).
