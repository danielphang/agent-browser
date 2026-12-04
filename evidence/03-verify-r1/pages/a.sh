#!/bin/bash
# usage: a.sh <transcript> abx-args...   runs abx against the verify Chrome (9336) and appends cmd/exit/stdout/stderr
T=$1; shift
export ABX_PORT=9336 ABX_PROFILE=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/verify/profile ABX_HOME=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/verify/home ABX_AGENT=${ABX_AGENT:-v} ABX_PACE=${ABX_PACE:-0}
s=$(python3 -c 'import time;print(time.time())')
out=$(uv run --project /Users/dphang/dev/agent-browser/abx abx "$@" 2>/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/verify/abxerr.$$); code=$?
e=$(python3 -c "import time;print(round(time.time()-$s,2))")
{ printf '$ ABX_AGENT=%s abx' "$ABX_AGENT"; printf ' %q' "$@"; echo; echo "[exit $code] [${e}s] [t0=$s]"; echo "--- stdout"; echo "$out"; echo "--- stderr"; cat /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/verify/abxerr.$$; echo; } | tee -a "$T"
rm -f /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/verify/abxerr.$$
