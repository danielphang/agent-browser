#!/bin/zsh
# #456 r1 verifier: stop a running t_abx.py with SIGTERM and list what is left.
# usage: sigterm.sh <tree root> <scratch base> <target: python|uv|group> <when: chrome|checkserver> [cdp] [web] [-- harness args]
#   target python = SIGTERM to the harness's python process; uv = to the `uv run` in front of it;
#          group  = to the whole process group the run was started in (uv, python, probe server, abx children).
#   when chrome = once the CDP port listens (Chrome is up); checkserver = once a check server listens on one of
#          web+1..web+9 (a check is mid-way, its in-process server up); abxstart = once Chrome is up and then the
#          harness has started its next abx command and that command's python process exists (uv's child).
#   Set AFTER=<seconds> to list listeners and the abx command's process again that long after the run exits.
root=$1 base=$2 target=$3 when=$4 cdp=${5:-9341} web=${6:-8781}
shift 6; [[ $1 == -- ]] && shift
cd $root
listeners() { for p in $cdp $(seq $web $((web + 10))); do lsof -nP -iTCP:$p -sTCP:LISTEN 2>/dev/null | tail -n +2 | awk -v p=$p '{print "  listening " p ": " $1 " pid " $2 " " $9}'; done; }
left() { pgrep -fl "$base" | sed 's/^/  process: /'; }
echo "# tree $(git rev-parse --short HEAD 2>/dev/null || echo archive) target=$target when=$when cdp=$cdp web=$web-$((web+9)) args=[$*] base=$base"
log=$base/run.log; mkdir -p $base
ABX_IT_CDP_PORT=$cdp ABX_IT_WEB_PORT=$web ABX_IT_BASE=$base python3 -c 'import os,sys; os.setsid(); os.execvp(sys.argv[1], sys.argv[1:])' \
  uv run --project abx python stealth-check/t_abx.py "$@" > $log 2>&1 &
uvpid=$!
t0=$(date +%s)
while true; do
  if [[ $when == chrome ]]; then lsof -nP -iTCP:$cdp -sTCP:LISTEN >/dev/null 2>&1 && break
  elif [[ $when == abxstart ]]; then
    if [[ -z $seen ]]; then lsof -nP -iTCP:$cdp -sTCP:LISTEN >/dev/null 2>&1 && { seen=1; sleep 3; }
    else py=$(pgrep -P $uvpid | head -1); u=$(pgrep -P $py -f "uv run" 2>/dev/null | head -1)
      [[ -n $u ]] && abxpy=$(pgrep -P $u | head -1) && [[ -n $abxpy ]] && { kill -TERM $py; sent=1; break; }; fi
    kill -0 $uvpid 2>/dev/null || { echo "run ended before $when"; break; }; sleep 0.02; continue
  else for p in $(seq $((web + 1)) $((web + 9))); do lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1 && break 2; done; fi
  (( $(date +%s) - t0 > 1500 )) && { echo "TIMEOUT waiting for $when"; break; }
  kill -0 $uvpid 2>/dev/null || { echo "run ended before $when"; break; }
  sleep 0.2
done
[[ $when != abxstart ]] && sleep 1
pypid=$(pgrep -P $uvpid | head -1)
echo "# after $(( $(date +%s) - t0 )) s: uv pid $uvpid, python pid $pypid, pgid $uvpid; last harness lines:"
grep -E "^(PASS|FAIL|INFO|NOT-EXERCISED|SETUP)" $log | tail -3 | cut -c1-200 | sed 's/^/  /'
echo "# before the signal:"; listeners
[[ -z $sent ]] && case $target in python) kill -TERM $pypid;; uv) kill -TERM $uvpid;; group) kill -TERM -- -$uvpid;; esac
echo "# SIGTERM sent to $target at $(date '+%T')$([[ -n $sent ]] && echo ' (abxstart: sent before the listing above, the moment the abx command'"'"'s python existed)')"
[[ -n $abxpy ]] && echo "# the abx command running then: pid $abxpy: $(ps -o command= -p $abxpy | cut -c1-160)"
wait $uvpid; rc=$?
echo "uv run exit=$rc after $(( $(date +%s) - t0 )) s"
sleep 2
echo "# 2 s after exit:"; listeners; left
echo "# harness log tail:"; tail -4 $log | cut -c1-200 | sed 's/^/  /'
if [[ -n $AFTER ]]; then sleep $AFTER; echo "# $AFTER s later:"; listeners; left
  [[ -n $abxpy ]] && echo "  abx command pid $abxpy: $(ps -o pid=,ppid=,etime=,command= -p $abxpy | cut -c1-160 || true)"
  pgrep -fl "user-data-dir=$base" | cut -c1-160 | sed 's/^/  chrome: /'; fi
