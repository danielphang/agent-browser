#!/bin/sh
# abx from worktree WT (default issue-288) against the throwaway Chrome on 9388; ABX_HOME from HOME288 (default $S/home)
WT=${WT:-/Users/dphang/dev/agent-browser-wt/issue-288}
ABX_PORT=9388 ABX_HOME=${HOME288:-/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/home} ABX_PROFILE=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i288/prof ABX_PACE=0 ABX_AGENT=r288 exec uv run --project $WT/abx abx "$@"
