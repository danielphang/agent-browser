#!/bin/sh
# #149 r1 verifier: run one t_abx.py check N times on a fresh throwaway Chrome each, logging the frontmost app and the
# load average before each run. Copied from ../r1-coder/repeat.sh with the verifier's own scratch folder (abx-it-149v).
# Usage: sh repeat.sh <tree> <check function> <N> <cdp port> <web port>
root=$1 fn=$2 n=$3 cdp=$4 web=$5
here=$(cd "$(dirname "$0")" && pwd)
i=1
while [ "$i" -le "$n" ]; do
  front=$(lsappinfo info -only bundleid "$(lsappinfo front)" | tr -d '\n' | sed 's/.*bundleID="\([^"]*\)".*/\1/')
  at=$(git -C "$root" rev-parse --short HEAD 2>/dev/null || echo "export of $(cat "$root/MAIN_SHA")")
  echo "== run $i of $n: $fn at $at ($root); front=$front; load=$(sysctl -n vm.loadavg)"
  out=$(ABX_IT_CDP_PORT=$cdp ABX_IT_WEB_PORT=$web ABX_IT_BASE=${TMPDIR:-/tmp}/abx-it-149v \
    uv run --project "$root/abx" python "$here/run_check.py" "$root" "$fn" 2>&1)
  rc=$?
  printf '%s\n' "$out" | grep -v "^ *\(Using\|Creating\|Building\|Built\|Installed\|Uninstalled\)"
  echo "exit $rc"
  i=$((i + 1))
done
