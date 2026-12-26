#!/bin/bash
# usage: sigterm.sh <harness .py, relative to the worktree> <py|uv> [t_abx args...]
# Starts a run on lane A ports, waits until its Chrome listens on the CDP port, sends SIGTERM to the run's python
# process (py) or to the `uv run` in front of it (uv), then lists what still listens and every process with the
# run's scratch folder on its command line.
cd /Users/dphang/dev/agent-browser-wt/issue-456 || exit 1
harness=$1; target=$2; shift 2
base=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/abx-it-456-term-$target-$(basename "$harness" .py)
ports="9335 8771 8772 8773 8774 8775 8776 8777 8778 8779 8780"

state() {
  for p in $ports; do
    lsof -nP -iTCP:"$p" -sTCP:LISTEN 2>/dev/null | awk -v p="$p" 'NR > 1 {print "listening " p ": " $1 " pid " $2 " " $9}'
  done
  pgrep -fl "$base" | sed 's/^/process: /' | cut -c1-200
}

echo "\$ ABX_IT_CDP_PORT=9335 ABX_IT_WEB_PORT=8771 ABX_IT_BASE=$base uv run --project abx python $harness $*   (at $(git rev-parse --short HEAD), started $(date +%T), load $(sysctl -n vm.loadavg))"
ABX_IT_CDP_PORT=9335 ABX_IT_WEB_PORT=8771 ABX_IT_BASE=$base uv run --project abx python "$harness" "$@" > "$base.out" 2>&1 &
uvpid=$!
for _ in $(seq 120); do
  lsof -nP -iTCP:9335 -sTCP:LISTEN >/dev/null 2>&1 && break
  sleep 0.5
done
sleep 3
pypid=$(pgrep -f "python.* $harness" | grep -v "^$uvpid\$" | head -1)
echo "uv pid $uvpid, python pid $pypid"
echo "--- before SIGTERM ($(date +%T))"
state
if [ "$target" = uv ]; then kill -TERM "$uvpid"; else kill -TERM "$pypid"; fi
echo "--- sent SIGTERM to the $target process"
wait "$uvpid"; echo "uv run exit=$?"
for _ in $(seq 40); do kill -0 "$pypid" 2>/dev/null || break; sleep 0.25; done
kill -0 "$pypid" 2>/dev/null && echo "python pid $pypid still running" || echo "python pid $pypid gone"
sleep 1
echo "--- after SIGTERM ($(date +%T)); nothing below this line means nothing listens and no process remains"
state
echo "--- run output"
cat "$base.out"
