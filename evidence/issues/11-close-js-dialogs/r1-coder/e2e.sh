export ABX_PORT=9341 ABX_PROFILE=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/spike11/p2 ABX_HOME=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/spike11/home2 ABX_PACE=0 ABX_AGENT=spike
cd /Users/dphang/dev/agent-browser-wt/issue-11
a() { echo "\$ abx $*"; /usr/bin/time -p uv run --project abx abx "$@" 2>&1; echo "[exit $?]"; }
a open "http://127.0.0.1:8781/dialog.html?tag=e2e"
SNAP=$(uv run --project abx abx snapshot); echo "$SNAP"
ref() { echo "$SNAP" | grep "button \"$1\"" | grep -o 'e[0-9]*' | tail -1; }
a click $(ref Confirm)
a text
a click $(ref Prompt) --dialog accept
a text
a open "http://127.0.0.1:8782/leave.html?tag=bu"
SNAP=$(uv run --project abx abx snapshot)
a click $(ref "Arm leave warning")
a open "http://127.0.0.1:8782/page2.html?tag=bu2"
a snapshot
a open "http://127.0.0.1:8782/page2.html?tag=bu3" --dialog accept
a snapshot
