#!/bin/bash
# One clean `claude -p` call: no settings sources (so no CLAUDE.md, AGENTS.md or memory file), no tools, run from an
# empty folder outside the repo. Usage: run_one.sh ROUND_DIR CELL ARM-RUN MODEL EFFORT   (EFFORT "default" = no --effort flag)
# Raw JSON (reply, usage, duration, model id) goes to ROUND_DIR/runs/CELL/ARM-RUN.json. Retries twice on an error reply.
R=$1; cell=$2; name=$3; model=$4; effort=$5
mkdir -p $R/runs/$cell $R/clean; cd $R/clean || exit 1
out=$R/runs/$cell/$name.json
[ -s $out ] && python3 -c "import json,sys; j=json.load(open('$out')); sys.exit(0 if not j.get('is_error') and j.get('result','').count('## P')>=4 else 1)" 2>/dev/null && { echo "$(date +%T) skip $cell/$name"; exit 0; }
eff=(); [ "$effort" != default ] && eff=(--effort $effort)
for try in 1 2 3; do
  claude -p --model $model "${eff[@]}" --setting-sources "" --tools "" --no-session-persistence --output-format json \
    < $R/prompts/$cell/$name.txt > $out 2> $R/runs/$cell/$name.err
  rc=$?
  if python3 -c "import json,sys; j=json.load(open('$out')); sys.exit(0 if not j.get('is_error') and j.get('result','').count('## P')>=4 else 1)" 2>/dev/null; then
    echo "$(date +%T) ok $cell/$name try $try"; exit 0; fi
  echo "$(date +%T) FAIL $cell/$name try $try rc $rc"; cp $out $out.try$try 2>/dev/null; sleep $((60*try))
done
exit 1
