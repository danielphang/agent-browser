#!/bin/zsh
# Cold-launch proof for #4: throwaway profile on 9335, local probe page; lsappinfo front before/during/after `abx open`.
WT=/Users/dphang/dev/agent-browser-wt/issue-4
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/cold-$(date +%H%M%S)
mkdir -p $S/profile $S/home; : > $S/probe.jsonl
front() { local a=$(lsappinfo front); echo "$(python3 -c 'import time;print(f"{time.time():.2f}")') $(lsappinfo info -only bundleid $a | grep -o 'bundleID="[^"]*"')"; }
nc -z 127.0.0.1 9335 && { echo "port 9335 busy - abort"; exit 2; }
pgrep -f "user-data-dir=$S/profile" && { echo "chrome already on profile"; exit 2; }
echo "chrome on 9335 before: none (nc -z 9335 -> $(nc -z 127.0.0.1 9335; echo $?))"
cd $WT; uv run --project abx python stealth-check/server.py stealth-check/www $S/probe.jsonl 8772 & SRV=$!
sleep 1
echo "BEFORE: $(front)"
( while [ ! -f $S/stop ]; do echo "SAMPLE: $(front)"; sleep 0.1; done ) & MON=$!
T0=$(python3 -c 'import time;print(f"{time.time():.2f}")'); echo "abx open start: $T0"
ABX_PORT=9335 ABX_PROFILE=$S/profile ABX_HOME=$S/home ABX_PACE=0 ABX_AGENT=cold uv run --project abx abx open "http://127.0.0.1:8772/index.html?tag=cold"; echo "abx exit=$?"
T1=$(python3 -c 'import time;print(f"{time.time():.2f}")'); echo "abx open end: $T1"
sleep 1; echo "AFTER+1s: $(front)"
sleep 2; echo "AFTER+3s: $(front)"
touch $S/stop; wait $MON
CP=$(pgrep -f "MacOS/Google Chrome .*--user-data-dir=$S/profile" | head -1); echo "test chrome pid=$CP bundle=com.google.Chrome"
pkill -f "user-data-dir=$S/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$S/profile"
echo "run dir: $S"
