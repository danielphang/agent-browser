#!/bin/bash
# Verifier e2e for #10: throwaway Chrome on 9343, local pages only.
S=$1; W=$2; E=$3
rm -rf $S/prof $S/home; mkdir -p $S/prof $S/home; : > $S/probe.jsonl; : > $S/keys.jsonl
export ABX_PORT=9343 ABX_PROFILE=$S/prof ABX_HOME=$S/home ABX_PACE=0 ABX_AGENT=v10
cd $W
python3 stealth-check/server.py stealth-check/www $S/probe.jsonl 8793 & P1=$!
python3 stealth-check/server.py $S/www $S/keys.jsonl 8794 & P2=$!
sleep 1
run(){ printf '$ abx'; printf ' %q' "$@"; echo; uv run --project abx abx "$@" 2>&1; echo "[exit $?]"; }
run open "http://127.0.0.1:8793/index.html?tag=v10"
run snapshot --max 3000 | grep -E 'textbox|exit'
run type e4 "José Ñoño 東京"
sleep 1
run open "http://127.0.0.1:8794/keys.html"
run snapshot
REF_I=$(uv run --project abx abx snapshot | grep 'textbox "Input box"' | grep -o 'e[0-9]*\]' | tr -d ']')
REF_T=$(uv run --project abx abx snapshot | grep 'textbox "Area box"' | grep -o 'e[0-9]*\]' | tr -d ']')
REF_C=$(uv run --project abx abx snapshot | grep 'textbox "Editable div"' | grep -o 'e[0-9]*\]' | tr -d ']')
echo "refs: inp=$REF_I ta=$REF_T ce=$REF_C"
run type $REF_I "José Ñoño 東京"
run type $REF_I "😀€ßØ𠀀" --clear
run type $REF_I "$(printf 'e\xcc\x81')" --clear
run type $REF_I "$(printf '\xe2\x9d\xa4\xef\xb8\x8f')" --clear
run type $REF_T "Ünïcödé 東京 😀"
run type $REF_C "José 東京"
echo "== refusals (exit 2, nothing typed)"
run type $REF_I "$(printf 'a\nb')"
run type $REF_I "$(printf '\xf0\x9f\x91\xa8\xe2\x80\x8d\xf0\x9f\x91\xa9')"
run type $REF_I "$(printf 'a\tb')"
sleep 1
echo "== action log (typed text must be redacted)"
grep -l "Ñoño\|東京" -r $S/home 2>/dev/null && echo "TYPED TEXT FOUND IN ABX_HOME" || echo "typed text not found under ABX_HOME"
pkill -f "user-data-dir=$S/prof"; kill $P1 $P2
