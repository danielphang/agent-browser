#!/bin/zsh
# #456 r2 verifier: V456-1 reproduction. Start t_abx.py with the given --only value and report whether it refuses
# before Chrome or starts a run (SIGTERM to the run once the CDP port listens, or after 30 s).
# usage: only_empty.sh <tree root> <scratch base> <cdp> <web> <only value>
zmodload zsh/datetime
root=$1 base=$2 cdp=$3 web=$4 val=$5
cd $root
listeners() { for p in $cdp $(seq $web $((web + 9))); do lsof -nP -iTCP:$p -sTCP:LISTEN 2>/dev/null | tail -n +2 | awk -v p=$p '{print "  listening " p ": " $1 " pid " $2}'; done; }
echo "# tree $root ($(git rev-parse --short HEAD 2>/dev/null || echo 'git archive')); t_abx.py: $(grep -n 'only = args.only' stealth-check/t_abx.py || echo 'no --only parsing')"
echo "# ABX_IT_BASE=$base ABX_IT_CDP_PORT=$cdp ABX_IT_WEB_PORT=$web uv run --project abx python stealth-check/t_abx.py --only '$val'"
mkdir -p $base; log=$base/run.log
t0=$EPOCHREALTIME
ABX_IT_CDP_PORT=$cdp ABX_IT_WEB_PORT=$web ABX_IT_BASE=$base uv run --project abx python stealth-check/t_abx.py --only "$val" > $log 2>&1 &
pid=$!
while kill -0 $pid 2>/dev/null; do
  if lsof -nP -iTCP:$cdp -sTCP:LISTEN >/dev/null 2>&1; then printf "CDP %s listening %.1f s in: the run started Chrome; SIGTERM to uv run\n" $cdp $((EPOCHREALTIME - t0)); kill -TERM $pid; break; fi
  (( EPOCHREALTIME - t0 > 30 )) && { echo "still running after 30 s; SIGTERM"; kill -TERM $pid; break; }
  sleep 0.1
done
wait $pid; rc=$?
printf "exit=%s after %.1f s\n" $rc $((EPOCHREALTIME - t0))
echo "# harness output (run dir line dropped):"; grep -v '^run dir' $log | head -8 | cut -c1-200 | sed 's/^/  /'
sleep 2
echo "# 2 s after exit, listeners on $cdp, $web-$((web+9)):"; listeners; echo "  (end)"
echo "# processes with user-data-dir=$base: $(pgrep -f "user-data-dir=$base" | wc -l | tr -d ' ')"
