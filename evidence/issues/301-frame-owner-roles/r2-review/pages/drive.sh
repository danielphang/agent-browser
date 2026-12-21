#!/bin/bash
# usage: drive.sh <abx project dir> <label>; headless Chrome 159 on 9341; _samesite.html on 127.0.0.1:8798, its iframe on 127.0.0.1:8799 (same site, cross-origin)
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/r2rev301
P=$1; L=$2
export ABX_PORT=9341 ABX_PROFILE=$S/prof ABX_HOME=$S/home-$L ABX_PACE=0
a() { echo "\$ abx $*"; uv run -q --project "$P" abx "$@" 2>&1; echo "exit=$?"; }
a open "http://127.0.0.1:8798/_samesite.html"
sleep 1.5
a snapshot
a text
a wait --text "port frame button" --timeout 4
