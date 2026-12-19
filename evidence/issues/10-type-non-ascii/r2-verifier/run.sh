#!/bin/bash
# Verifier r2 e2e for #10: throwaway Chrome on 9345 + throwaway profile, local pages only (probe index.html, keys.html).
S=$1; W=$2; E=$3
rm -rf $S/prof $S/home $S/www; mkdir -p $S/prof $S/home $S/www; cp $E/keys.html $S/www/; : > $S/probe.jsonl; : > $S/keys.jsonl
export ABX_PORT=9345 ABX_PROFILE=$S/prof ABX_HOME=$S/home ABX_PACE=0 ABX_AGENT=v10r2
cd $W
python3 stealth-check/server.py stealth-check/www $S/probe.jsonl 8796 & P1=$!
python3 stealth-check/server.py $S/www $S/keys.jsonl 8797 & P2=$!
sleep 1
run(){ printf '$ abx'; printf ' %q' "$@"; echo; uv run --project abx abx "$@" 2>&1; echo "[exit $?]"; }
ref(){ uv run --project abx abx snapshot --max 4000 | grep "textbox \"$1\"" | grep -o 'e[0-9]*\]' | head -1 | tr -d ']'; }
echo "== 1. issue proof on the probe page"
run open "http://127.0.0.1:8796/index.html?tag=v10r2"
R=$(ref "Name field"); echo "ref Name field=$R"
run type $R "José Ñoño 東京"
sleep 1
echo "== 2. keys.html"
run open "http://127.0.0.1:8797/keys.html"
I=$(ref "Input box"); T=$(ref "Area box"); C=$(ref "Editable div"); echo "refs inp=$I ta=$T ce=$C"
run type $I "山田　太郎"
run type $T "$(printf 'a\xe2\x80\x89b\xe2\x81\x9fc\xe1\x9a\x80d 10\xc2\xa0000\xe2\x80\xaf\xe2\x82\xac')"
run type $C "$(printf 'Jos\xc3\xa9\xe3\x80\x80\xe6\x9d\xb1\xe4\xba\xac 10\xc2\xa0\xe2\x82\xac')"
run type $I "$(printf '\xc4\xb0\xe2\x84\xaa\xe2\x84\xab \xf0\x9f\x91\x8d\xf0\x9f\x8f\xbd\xf0\x9f\x87\xaf\xf0\x9f\x87\xb5')" --clear
run type $T "Hello, World! ~42" --clear
echo "== 3. refusals (expect exit 2, nothing typed)"
run type $I "$(printf 'a\xe2\x80\x8db')"
run type $I "$(printf 'a\xe2\x80\x8eb')"
run type $I "$(printf 'a\xc2\xadb')"
run type $I "$(printf 'a\xe2\x80\xa8b')"
run type $I "$(printf 'a\xee\x80\x80b')"
sleep 1
run text
echo "== action log (typed text must be redacted)"
grep -rl "Ñoño\|東京\|山田" $S/home 2>/dev/null && echo "TYPED TEXT FOUND IN ABX_HOME" || echo "typed text not found under ABX_HOME"
pkill -f "user-data-dir=$S/prof"; kill $P1 $P2
