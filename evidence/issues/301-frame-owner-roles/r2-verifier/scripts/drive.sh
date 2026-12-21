#!/bin/bash
# usage: drive.sh <abx project dir> <label> <page> <names...>
# Runs open, snapshot, text, wait --text and click on each named frame's button, against headless Chrome on 9343.
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/r2v301
P=$1; L=$2; PAGE=$3; shift 3
export ABX_PORT=9343 ABX_PROFILE=$S/prof ABX_HOME=$S/home-$L
a() { echo "\$ abx $*"; uv run -q --project "$P" abx "$@" 2>&1; echo "exit=$?"; }
a open "http://127.0.0.1:8792/$PAGE"
sleep 1.5
a snapshot > $S/snap-$L.txt; cat $S/snap-$L.txt
a text
for n in "$@"; do a wait --text "$n frame button" --timeout 4; done
for n in "$@"; do
  ref=$(grep -E "button \"$n frame button\" \[f[0-9]+e[0-9]+\]" $S/snap-$L.txt | sed -E 's/.*\[(f[0-9]+e[0-9]+)\].*/\1/' | head -1)
  if [ -n "$ref" ]; then a click "$ref"; else echo "# $n: no frame ref in snapshot, click skipped"; fi
done
echo '# after clicks: text'
a text | grep -E "clicked|exit="
