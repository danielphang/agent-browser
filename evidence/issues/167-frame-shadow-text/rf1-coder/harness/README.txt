#167 rf1 coder harness (local pages only; throwaway Chrome on 9335 with its own profile; server 127.0.0.1:8773).
Trees: `git archive` of c025383 (r1 head, "before"), of 7e9bc3c (this fix wave, "after"), and a "main" tree: c025383
with abx/abx/cli.py and page.py from 9a22d50 (main's code), as r1-verifier/harness built it. The server serves the
before tree's stealth-check/www with r1-verifier/harness/pages/*.html and pages/*.html copied in.
  python3 rf1bench.py <www> <out> <trials> <S1,S2,...|all> name=<tree>...  -> ../repro (2 trials, main+before),
      ../bench (5 trials, main+before+after, trees alternating per trial); summary.txt, results.json, transcript.txt,
      cdp.jsonl.gz (gunzip before rerunning phase.py)
  python3 phase.py ../bench                                                  -> ../bench/latency-phase.txt
  uv run --project <tree>/abx python spike_frames.py <base> <kinds>...       -> ../spike-frames.txt (before tree)
  uv run --project <tree>/abx python spike_seen.py <base> <pages>...         -> ../spike-seen.txt (fix tree)
drive.py (from r1-verifier/harness) runs one abx command in-process and logs every CDP message to $V167_CDPLOG.
