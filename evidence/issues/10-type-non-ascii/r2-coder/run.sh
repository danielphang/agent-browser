#!/bin/bash
# Coder r2 e2e for V1: throwaway Chrome on 9344, throwaway profile, local keys.html only (copied from r1-verifier).
S=$1; W=$2
: > $S/keys.jsonl
export ABX_PORT=9344 ABX_PROFILE=$S/prof ABX_HOME=$S/home ABX_PACE=0 ABX_AGENT=c10r2
cd $W
python3 stealth-check/server.py $S/www $S/keys.jsonl 8795 & P=$!
sleep 1
run(){ printf '$ abx'; printf ' %q' "$@"; echo; uv run --project abx abx "$@" 2>&1; echo "[exit $?]"; }
run open "http://127.0.0.1:8795/keys.html"
SNAP=$(uv run --project abx abx snapshot); echo "$SNAP"
REF_I=$(echo "$SNAP" | grep 'textbox "Input box"' | grep -o 'e[0-9]*\]' | tr -d ']')
REF_T=$(echo "$SNAP" | grep 'textbox "Area box"' | grep -o 'e[0-9]*\]' | tr -d ']')
run type $REF_I '山田　太郎'
run type $REF_T "$(printf '10\xc2\xa0000\xe2\x80\xaf\xe2\x82\xac')"
echo "== still refused"
run type $REF_I "$(printf 'a\tb')"
sleep 1
pkill -f "user-data-dir=$S/prof"; kill $P
