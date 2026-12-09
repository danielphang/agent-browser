#!/bin/sh
# abx from the worktree given in WT (default: issue-287) against the throwaway Chrome on 9387
WT=${WT:-/Users/dphang/dev/agent-browser-wt/issue-287}
ABX_PORT=9387 ABX_HOME=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287/home ABX_PROFILE=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i287/prof ABX_PACE=0 ABX_AGENT=r287 exec uv run --project $WT/abx abx "$@"
