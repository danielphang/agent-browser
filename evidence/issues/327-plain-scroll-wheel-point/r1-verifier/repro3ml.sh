#!/bin/bash
# #327 r1 verifier: modal.html?lock (repro3.sh case ML) N times (default 8), with the pointer the scroll left, to see
# whether a body=0 run follows where the random central point fell. CODE=<abx project dir>; Chrome 9343 + 8792.
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v327
CODE=${CODE:?}
HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
a() { ABX_PORT=9343 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=v327 uv run -q --project "$CODE" abx "$@"; }
for i in $(seq 1 ${N:-8}); do
  a open "http://127.0.0.1:8792/modal.html?lock&tag=v3m$i" >/dev/null; a scroll down 600 | head -1 | tr '\n' ' '
  a text 2>/dev/null | grep -E '^body=' | head -1 | tr '\n' ' '
  python3 -c 'import json,sys; print("pointer:", json.load(open(sys.argv[1])).get("mouse"))' "$HOMEDIR/agents/v327.json"
done
