#!/bin/zsh
# usage: ab br|main <abx args...>   — echoes the command, runs it, prints exit code
which=$1; shift
if [[ $which == br ]]; then proj=/Users/dphang/dev/agent-browser-wt/issue-116/abx; agent=vb; else proj=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116/main/abx; agent=vm; fi
echo "$ [$which] abx $*"
ABX_PORT=9340 ABX_PROFILE=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116/profile ABX_HOME=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116/home-$which ABX_PACE=0 ABX_AGENT=$agent CDPLOG=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116/cdp-$which.log uv run -q --project $proj python /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116/scripts/cdplog.py "$@" 2>&1
echo "exit=$?"
