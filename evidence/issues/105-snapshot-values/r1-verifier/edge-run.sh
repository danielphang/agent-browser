#!/bin/bash
# r1 verifier: drive real abx (throwaway Chrome on 9335, scratch profile) against edge.html, for one tree ($1 = repo root).
# usage: edge-run.sh <tree> <scratch> ; prints every command, exit code, stdout+stderr.
TREE=$1; SC=$2; RUN=$SC/edge-$(date +%s)-$RANDOM; mkdir -p $RUN/profile $RUN/home
export ABX_PORT=9335 ABX_PROFILE=$RUN/profile ABX_HOME=$RUN/home ABX_PACE=0 ABX_AGENT=edge
python3 $TREE/stealth-check/server.py $SC/edge-www $RUN/probe.jsonl 8773 & SRV=$!
sleep 0.5
run(){ echo "\$ abx $*"; uv run --project $TREE/abx abx "$@" 2>&1; echo "[exit $?]"; echo; }
echo "# tree=$TREE ($(cd $TREE && git rev-parse --short HEAD 2>/dev/null || echo archive))"
run open http://127.0.0.1:8773/edge.html
run snapshot
run snapshot --find "Tick"
REF=$(uv run --project $TREE/abx abx snapshot 2>/dev/null | grep 'checkbox "Tick me"' | grep -o 'e[0-9]*' | tail -1)
run click $REF
run snapshot --find "Tick"
REF=$(uv run --project $TREE/abx abx snapshot 2>/dev/null | grep 'textbox "Placeholder only"' | grep -o '\[e[0-9]*\]' | tr -d '[]')
run type $REF "12/04/2026"
run snapshot --find "Placeholder"
run snapshot --all --max 4000
echo "# probe log (page-side measurements)"; cat $RUN/probe.jsonl
kill $SRV; pkill -f "user-data-dir=$RUN/profile"; sleep 1; pgrep -f "user-data-dir=$RUN/profile" && echo "chrome still alive" || echo "chrome stopped"
