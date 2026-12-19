#!/bin/bash
# usage: mutrun.sh <scratch tree> <orig t_abx.py> <header> mutation...
set -u
tree=$1; orig=$2; header=$3; shift 3
MUTATE=/Users/dphang/dev/agent-browser-wt/issue-270/evidence/issues/270-unreported-checks/r1-verifier/mutate.py
echo "$header"
for m in "$@"; do
  echo "=== mutation: $m"
  python3 -I "$MUTATE" "$tree/stealth-check/t_abx.py" "$orig" "$m"
  diff "$orig" "$tree/stealth-check/t_abx.py"
  echo '$ cd <scratch tree>/abx && uv run pytest -q tests/test_it_status.py'
  out=$(cd "$tree/abx" && uv run pytest -q tests/test_it_status.py 2>&1); rc=$?
  echo "$out" | grep -E '^(FAILED|[0-9]+ (passed|failed))'
  echo "[exit $rc]"
done
