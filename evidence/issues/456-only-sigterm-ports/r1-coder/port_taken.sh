#!/bin/bash
# usage: port_taken.sh <host> <port>
# Holds host:port with a listener, runs the full harness on lane A ports with a 120 s limit, then lists the CDP port's
# listeners, the run's processes and whether the run wrote a transcript (an abx command ran).
cd /Users/dphang/dev/agent-browser-wt/issue-456 || exit 1
host=$1; port=$2
base=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/abx-it-456-taken-$port
python3 -c "import socket, sys, time; s = socket.create_server((sys.argv[1], int(sys.argv[2])), family=socket.AF_INET6 if ':' in sys.argv[1] else socket.AF_INET); time.sleep(60)" "$host" "$port" &
hold=$!
sleep 1
echo "# a listener holds [$host]:$port: $(lsof -nP -iTCP:"$port" -sTCP:LISTEN 2>/dev/null | awk 'NR>1{print $1, "pid", $2, $9}')"
echo "\$ ABX_IT_CDP_PORT=9335 ABX_IT_WEB_PORT=8771 ABX_IT_BASE=$base uv run --project abx python stealth-check/t_abx.py   (at $(git rev-parse --short HEAD), $(date +%T))"
t0=$(date +%s)
ABX_IT_CDP_PORT=9335 ABX_IT_WEB_PORT=8771 ABX_IT_BASE=$base timeout 120 uv run --project abx python stealth-check/t_abx.py 2>&1
echo "exit=$? after $(( $(date +%s) - t0 )) s"
echo "--- after: CDP port 9335 listeners and processes with the scratch folder (none below means none)"
lsof -nP -iTCP:9335 -sTCP:LISTEN 2>/dev/null | tail -n +2
pgrep -fl "$base" | cut -c1-160
echo "--- transcript files (an abx command ran): $(ls "$base"/*/transcript.txt 2>/dev/null | wc -l | tr -d ' ')"
kill $hold
