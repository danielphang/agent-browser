#!/bin/bash
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v301
W=/Users/dphang/dev/agent-browser-wt/issue-301
export ABX_PORT=9344 ABX_PROFILE=$S/prof ABX_HOME=$S/home-timing
echo "# wall time of abx snapshot and abx text --max 200000 on _many.html (20 000 elements, 100 same-origin iframes); headless Chrome 159 on 9344; interleaved main/branch rounds; each run includes uv start-up"
echo "# loadavg at start: $(sysctl -n vm.loadavg)"
uv run -q --project $W/abx abx open http://127.0.0.1:8790/_many.html; sleep 3
for r in 1 2 3; do
  for side in main branch; do
    if [ $side = main ]; then P=$S/main/abx; else P=$W/abx; fi
    echo "## round $r $side"
    for c in snapshot text; do for k in 1 2 3; do
      t0=$(python3 -c 'import time;print(time.time())')
      out=$(uv run -q --project $P abx $c --max 200000 2>&1); ec=$?
      t1=$(python3 -c 'import time;print(time.time())')
      echo "$c run=$k exit=$ec secs=$(python3 -c "print(round($t1-$t0,3))") iframe_lines=$(echo "$out" | grep -c '^ *- iframe')"
    done; done
  done
done
echo "# loadavg at end: $(sysctl -n vm.loadavg)"
