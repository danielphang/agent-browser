#!/bin/sh
# #149: run one t_abx.py check N times, each on a fresh throwaway Chrome, with the frontmost app and load average
# before each run. Usage: sh repeat.sh <worktree> <check function> <N> [cdp port] [web port]
root=$1 fn=$2 n=$3 cdp=${4:-9341} web=${5:-8781}
here=$(cd "$(dirname "$0")" && pwd)
i=1
while [ "$i" -le "$n" ]; do
  front=$(lsappinfo info -only bundleid "$(lsappinfo front)" | tr -d '\n' | sed 's/.*bundleID="\([^"]*\)".*/\1/')
  at=$(git -C "$root" rev-parse --short HEAD 2>/dev/null || echo "export of $(cat "$root/MAIN_SHA")")
  git -C "$root" status --porcelain -- abx stealth-check 2>/dev/null | grep -q . && at="$at+uncommitted"
  echo "== run $i of $n: $fn at $at ($root); front=$front; load=$(sysctl -n vm.loadavg)"
  out=$(ABX_IT_CDP_PORT=$cdp ABX_IT_WEB_PORT=$web ABX_IT_BASE=${TMPDIR:-/tmp}/abx-it-149 \
    uv run --project "$root/abx" python "$here/run_check.py" "$root" "$fn" 2>&1)
  rc=$?
  printf '%s\n' "$out" | grep -v "^ *\(Using\|Creating\|Building\|Built\|Installed\|Uninstalled\)"
  echo "exit $rc"
  i=$((i + 1))
done
