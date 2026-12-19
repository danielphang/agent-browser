#!/bin/bash
# usage: itrun.sh <tree dir> <label> <tree description>
# One lane-A2 t_abx.py run of <tree dir>; writes screen-state-<label>.txt, loadavg-<label>.txt (start),
# loadavg-<label>-end.txt, integration-<label>.txt and it-<label>/ beside this script.
set -u
tree=$1; label=$2; desc=$3
E=$(cd "$(dirname "$0")" && pwd)
lsappinfo info -only bundleid "$(lsappinfo front)" > "$E/screen-state-$label.txt" 2>&1
sysctl -n vm.loadavg > "$E/loadavg-$label.txt"
{
  echo "\$ cd <$label tree> && ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=\$TMPDIR/abx-it-a2 uv run --project abx python stealth-check/t_abx.py --out $E/it-$label   # tree: $desc; dir: $tree; started $(date)"
  cd "$tree" && ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2 uv run --project abx python stealth-check/t_abx.py --out "$E/it-$label" 2>&1
  rc=$?
  echo "[exit $rc] finished $(date)"
} > "$E/integration-$label.txt"
sysctl -n vm.loadavg > "$E/loadavg-$label-end.txt"
gzip -f "$E/it-$label/probe-abx.jsonl" 2>/dev/null
tail -3 "$E/integration-$label.txt"
