#!/bin/bash
# rf1 coder: `click` x3 on each range of a page, with main's or the branch's abx; prints each click's first line and the slider's value after it, then the page's event log.
# usage: ranges.sh <main|branch> <cdp port> <page>
S=$(cd "$(dirname "$0")" && pwd); SIDE=$1; PORT=$2; PAGE=$3
case $SIDE in main) P=$S/main/abx;; branch) P=/Users/dphang/dev/agent-browser-wt/issue-412/abx;; esac
export ABX_PORT=$PORT ABX_PROFILE=$S/run-$SIDE-$PORT/profile ABX_HOME=$S/run-$SIDE-$PORT/home ABX_PACE=0 ABX_AGENT=v412
abx() { uv run -q --project $P abx "$@"; }
abx open "http://127.0.0.1:8781/$PAGE?v=$SIDE$RANDOM" | head -1
abx snapshot > $S/snap-$SIDE.txt; grep slider $S/snap-$SIDE.txt
for ref in $(grep slider $S/snap-$SIDE.txt | sed -E 's/.*\[(e[0-9]+)\].*/\1/'); do
  for i in 1 2 3; do out=$(abx click $ref 2>&1); code=$?; echo "$SIDE \$ abx click $ref -> ${out%%$'\n'*} [exit $code] | after: $(abx snapshot | grep "\[$ref\]")"; done
done
abx text | grep '^LOG'
