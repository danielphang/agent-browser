Runs against the first tests commit d922943 (before amend).
- integration.txt: unmodified abx, new C10 check FAILED falsely: the far-target click's bowed path left the viewport
  at x<0 (no pointer events outside), re-entering 500 ms later on the left border -> counted as a new burst with a
  531 px "jump" (end [0.54, 633.7] -> start [0.80, 1165.2]). Fix: a gap whose both ends are on the viewport border is
  an exit/re-entry, not a reset (C10_EDGE_PX); corner radius 50 -> 10 px.
- red.txt / red-b.txt: mutation A / B, the check FAILED as intended.
- replay-revised-check.txt: the revised check replayed on these three probe logs: 0 jumps on the clean run (1 exempt
  edge gap), 9 jumps + 10 corner starts for mutation A, 10 jumps for mutation B.
The tests commit was amended (unpushed) with the revised check; the final red/green runs are in r1-coder/.
