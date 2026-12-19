#!/bin/bash
# Run every arm as a clean `claude -p` from an empty folder outside the repo: no settings sources (so no CLAUDE.md,
# AGENTS.md or memory files), no tools. Each arm's raw JSON goes to <round>/skills/runs/<arm>.json.
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad
cd $S/clean || exit 1
run() { # round arm model
  mkdir -p $1/skills/runs
  claude -p --model $3 --setting-sources "" --tools "" --no-session-persistence --output-format json \
    < $1/skills/prompts/$2.txt > $1/skills/runs/$2.json 2> $1/skills/runs/$2.err
  echo "$(date +%T) $2 ($1) exit $?"
}
R=$S/round-4; D=$S/round-4-drafts
for a in full-a full-b rules-a rules-b control; do run $R $a opus & done
run $R rules-sonnet sonnet &
for a in none-a none-b rules-a rules-b full-a full-b; do run $D $a opus & done
wait
