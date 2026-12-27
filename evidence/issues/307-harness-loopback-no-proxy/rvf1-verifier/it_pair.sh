#!/bin/bash
# #307 rvf1 verifier: regression runs after the merge with main and the RV1 fix. Two lane-A2 integration runs, one
# after the other, both with no proxy in the environment (http_proxy/https_proxy/HTTP_PROXY/HTTPS_PROXY/no_proxy unset):
#   it-branch-noproxy.txt  the branch at HEAD (this worktree)
#   it-main-noproxy.txt    origin/main, unpacked with git archive into a scratch folder
# Compared with compare_runs.py: main vs branch is the regression run; branch-noproxy vs rvf1-coder/it-branch-proxied.txt
# is the issue's "same results with and without a proxy" proof.
# Decision written before running: a check that passes on main and fails on the branch (and is not one of the known
# #209 stray-keyup flakes, #164 V1 / #164 RV1) is a regression to repeat 3 times; anything else is no regression.
# Usage: it_pair.sh <main tree>. Appends screen-state.txt and loadavg.txt in this folder before each run.
set -u
V="$(cd "$(dirname "$0")" && pwd)"
MAIN=$1 BR=/Users/dphang/dev/agent-browser-wt/issue-307
run() {  # <label> <tree>
  local OUT="$V/$1.txt"
  { echo "# before $1.txt, $(date '+%F %T')"; lsappinfo info -only bundleid "$(lsappinfo front)"; } >> "$V/screen-state.txt"
  { echo "# before $1.txt, $(date '+%F %T')"; sysctl -n vm.loadavg; } >> "$V/loadavg.txt"
  cd "$2" || exit 2
  {
    echo "\$ env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY -u no_proxy -u NO_PROXY ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=\$TMPDIR/abx-it-a2 uv run --project abx python stealth-check/t_abx.py   # tree=$2 HEAD=$(git -C "$2" rev-parse --short HEAD 2>/dev/null || echo "git archive origin/main $(git -C "$BR" rev-parse --short origin/main)"); started $(date '+%F %T')"
    env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY -u no_proxy -u NO_PROXY \
      ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE="$TMPDIR/abx-it-a2" \
      uv run --project abx python stealth-check/t_abx.py 2>&1
    echo "[exit $?] finished $(date '+%F %T')"
  } > "$OUT"
  tail -2 "$OUT"
}
run it-branch-noproxy "$BR"
run it-main-noproxy "$MAIN"
