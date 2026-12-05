#!/bin/bash
# rf1 verifier: full (uncapped) snapshot of the closed-drawer and non-modal pages to check the dialog role line stays in
# DOM order (after the page content) and no note. Throwaway Chrome 9350, local server 8790. Usage: <wt> <www> <rundir>
WT=$1; WWW=$2; RUN=$3
mkdir -p "$RUN/profile" "$RUN/home"
python3 "$WT/stealth-check/server.py" "$WWW" "$RUN/probe.jsonl" 8790 & SRV=$!
sleep 1
export ABX_PORT=9350 ABX_PROFILE="$RUN/profile" ABX_HOME="$RUN/home" ABX_PACE=0 ABX_AGENT=rf1verifier
B=http://127.0.0.1:8790
for p in offscreen nonmodal; do
  echo "########## $p.html"
  uv run --project "$WT/abx" abx open "$B/$p.html?tag=rf1v-full" >/dev/null; echo "[open exit $?]"
  uv run --project "$WT/abx" abx snapshot --max 200000 > "$RUN/$p.snap"; echo "[snapshot exit $?]"
  echo "total lines: $(wc -l < "$RUN/$p.snap")"; echo "line 2: $(sed -n 2p "$RUN/$p.snap")"
  echo "dialog/alertdialog lines (line no):"; grep -nE '^ *- (dialog|alertdialog) ' "$RUN/$p.snap"
  echo "last page 'Book row' line no: $(grep -n 'Book row' "$RUN/$p.snap" | tail -1)"
  echo "behind note count: $(grep -c 'behind it' "$RUN/$p.snap")"; echo
done
pkill -f "user-data-dir=$RUN/profile"; kill $SRV; sleep 1; pkill -9 -f "user-data-dir=$RUN/profile"; true
