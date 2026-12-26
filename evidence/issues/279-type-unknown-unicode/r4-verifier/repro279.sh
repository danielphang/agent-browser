#!/bin/bash
# Usage: repro279.sh <tree root> <label> <scratch dir>. Throwaway Chrome on CDP 9344, local probe server on 8791.
# Types "so tired U+1FAE9 U+20C1" into index.html's Name field with abx, then prints the probe's last report of that field.
T=$1; L=$2; S=$3/$2; rm -rf "$S"; mkdir -p "$S/profile" "$S/home"
cd "$T" || exit 9
echo "# tree $T ($L) at $(date -u +%FT%TZ)"
python3 -I stealth-check/server.py stealth-check/www "$S/probe.jsonl" 8791 & SRV=$!
sleep 1
export ABX_PORT=9344 ABX_PROFILE="$S/profile" ABX_HOME="$S/home" ABX_PACE=0 ABX_AGENT=v4
run() { echo "\$ abx $*"; uv run --project abx abx "$@"; echo "exit=$?"; }
run open "http://127.0.0.1:8791/index.html?tag=v4"
SNAP=$(uv run --project abx abx snapshot); echo "$SNAP" | grep -n "Name field"
REF=$(echo "$SNAP" | grep 'textbox "Name field"' | grep -o 'e[0-9][0-9]*' | head -1)
echo "ref=$REF"
FACE=$(python3 -I -c 'print(chr(0x1FAE9))'); RIYAL=$(python3 -I -c 'print(chr(0x20C1))')
echo "chars: $(python3 -I -c 'import sys; print([hex(ord(c)) for c in sys.argv[1]+sys.argv[2]])' "$FACE" "$RIYAL")"
run type "$REF" "so tired $FACE $RIYAL"
sleep 2
run press "$FACE"
sleep 2
python3 -I - "$S/probe.jsonl" <<'PY'
import json, sys
lines = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
last = [l for l in lines if "index.html" in l.get("url", l.get("page", ""))] or lines
l = last[-1]
print("probe lines:", len(lines))
print("typebox =", ascii(l.get("fields", {}).get("typebox")))
ev = [e for e in l.get("x", {}).get("inputEv", []) if e.get("el") == "typebox" and e.get("ty") == "input"]
print("input events (data, inputType, trusted):", ascii([(e["data"], e["it"], e["tr"]) for e in ev]))
keys = l.get("x", {}).get("keys", l.get("keys", []))
print("keydowns on typebox (key, code, keyCode):", ascii([(k.get("key"), k.get("code"), k.get("kc")) for k in keys if k.get("el") == "typebox" and k.get("ty") == "d"]))
PY
pkill -f "user-data-dir=$S/profile"; kill $SRV; wait $SRV 2>/dev/null
echo "# cleaned up"
