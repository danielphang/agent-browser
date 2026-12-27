#!/bin/bash
# Run hunt.py with main's abx (git archive of origin/main, see main-tree.txt) then the branch's, same plan, same port.
# usage: run-hunt.sh <main abx dir> <tag> <plan...>
cd "$(dirname "$0")"
MAIN=$1; TAG=$2; shift 2
for side in main branch; do
  tree=$MAIN; [ $side = branch ] && tree=$(cd ../../../../abx && pwd)
  { echo "\$ python3 hunt.py $side-abx $side hunt$TAG-$side.jsonl $*   (branch HEAD $(git rev-parse --short HEAD); main af9ed17a)"
    date; python3 hunt.py "$tree" $side hunt$TAG-$side.jsonl "$@" 2>&1; echo "[exit $?]"; } > hunt$TAG-$side-run.txt
done
