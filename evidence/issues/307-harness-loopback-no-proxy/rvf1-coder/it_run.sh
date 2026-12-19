#!/bin/bash
# #307 rvf1 coder (copied from r2-verifier/it_run.sh, proxy from r2-verifier/refusing_proxy.py): one lane-A2 integration run of <tree>'s t_abx.py behind refusing_proxy.py on <proxy port>, with
# http_proxy/https_proxy/HTTP_PROXY/HTTPS_PROXY on it and no_proxy/NO_PROXY unset.
# Usage: it_run.sh <label> <tree root> <proxy port>. Writes <label>.txt, <label>-proxy-log.txt, and appends to
# screen-state.txt and loadavg.txt in this folder.
set -u
V="$(cd "$(dirname "$0")" && pwd)"
LABEL=$1 TREE=$2 PP=$3
OUT="$V/$LABEL.txt" PLOG="$V/$LABEL-proxy-log.txt"
: > "$PLOG"
{ echo "# before $LABEL.txt, $(date '+%F %T')"; lsappinfo info -only bundleid "$(lsappinfo front)"; } >> "$V/screen-state.txt"
{ echo "# before $LABEL.txt, $(date '+%F %T')"; sysctl -n vm.loadavg; } >> "$V/loadavg.txt"
python3 "$V/../r2-verifier/refusing_proxy.py" "$PP" "$PLOG" & PROXY=$!
sleep 0.5
cd "$TREE" || exit 2
{
  echo "\$ env -u no_proxy -u NO_PROXY http_proxy=http://127.0.0.1:$PP https_proxy=http://127.0.0.1:$PP HTTP_PROXY=http://127.0.0.1:$PP HTTPS_PROXY=http://127.0.0.1:$PP ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=\$TMPDIR/abx-it-a2 uv run --project abx python stealth-check/t_abx.py   # tree=$TREE HEAD=$(git -C "$TREE" rev-parse --short HEAD 2>/dev/null || echo 'git archive origin/main'); started $(date '+%F %T')"
  env -u no_proxy -u NO_PROXY http_proxy=http://127.0.0.1:$PP https_proxy=http://127.0.0.1:$PP \
    HTTP_PROXY=http://127.0.0.1:$PP HTTPS_PROXY=http://127.0.0.1:$PP \
    ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE="$TMPDIR/abx-it-a2" \
    uv run --project abx python stealth-check/t_abx.py 2>&1
  echo "[exit $?] finished $(date '+%F %T')"
} > "$OUT"
kill $PROXY
echo "# proxy log lines: $(wc -l < "$PLOG")" >> "$OUT"
tail -3 "$OUT"
