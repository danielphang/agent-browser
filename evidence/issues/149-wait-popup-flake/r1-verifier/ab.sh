#!/bin/sh
# #149 r1 verifier: alternate one run of a t_abx.py check on main (an export with MAIN_SHA) and one on the branch, N
# pairs. Usage: sh ab.sh <main tree> <branch tree> <check function> <N> <cdp port> <web port>
here=$(cd "$(dirname "$0")" && pwd)
i=1
while [ "$i" -le "$4" ]; do
  echo "##### pair $i of $4"
  sh "$here/repeat.sh" "$1" "$3" 1 "$5" "$6"
  sh "$here/repeat.sh" "$2" "$3" 1 "$5" "$6"
  i=$((i + 1))
done
