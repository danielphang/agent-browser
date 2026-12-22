Verifier r1 (#349) ad hoc runs on a throwaway Chrome (CDP 9345, profile in the session scratchpad) and a local server
(stealth-check/server.py on 127.0.0.1:8790 serving a copy of stealth-check/www plus edges.html and bigen.html).
- edges.html: the page; drive.py: the driver. branch.txt/.json and branch-summary.txt: branch abx (HEAD 5d82ec02);
  main.txt/.json and main-summary.txt: origin/main 9d4d943a abx, extracted with git archive.
- frames.txt: wait --ref on frame refs of frames.html (same-origin f1, cross-site f2).
- probe-tally.txt: the probe rows edges.html posted during the branch run: no input, no page-visible CDP flag.
