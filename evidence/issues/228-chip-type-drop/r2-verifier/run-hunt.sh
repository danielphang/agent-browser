#!/bin/bash
# r2 verifier: run hunt.py with main's abx (git archive af9ed17a abx, see main-tree.txt) then the branch's, same plan,
# same ports (CDP 9348, web 8790). usage: run-hunt.sh <main abx dir> <tag> <plan...>
cd "$(dirname "$0")"
MAIN=$1; TAG=$2; shift 2
for side in main branch; do
  tree=$MAIN; [ $side = branch ] && tree=$(cd ../../../../abx && pwd)
  { echo "\$ python3 hunt.py $side-abx $side hunt$TAG-$side.jsonl $*   (branch HEAD $(git rev-parse --short HEAD); main af9ed17a)"
    date; python3 hunt.py "$tree" $side hunt$TAG-$side.jsonl "$@" 2>&1; echo "[exit $?]"; date; } > hunt$TAG-$side-run.txt
done
