#!/bin/sh
# #149: alternate one run of a t_abx.py check on main (a `git archive` export with MAIN_SHA) and one on the branch,
# N times each. Usage: sh ab.sh <main export> <worktree> <check function> <N> [cdp port] [web port]
main=$1 branch=$2 fn=$3 n=$4
here=$(cd "$(dirname "$0")" && pwd)
i=1
while [ "$i" -le "$n" ]; do
  echo "##### pair $i of $n"
  sh "$here/repeat.sh" "$main" "$fn" 1 "$5" "$6"
  sh "$here/repeat.sh" "$branch" "$fn" 1 "$5" "$6"
  i=$((i + 1))
done
