#!/bin/bash
# One clean `claude -p` call: no settings sources (so no CLAUDE.md, AGENTS.md or memory file), no tools, run from an
# empty folder outside the repo. Usage: run_one.sh ROUND_DIR CLEAN_DIR CELL ARM-RUN MODEL
# Round 5's script with the empty folder passed in and no --effort flag (every round-6 call runs at the CLI's default).
# Raw JSON (reply, usage, duration, model id) goes to ROUND_DIR/runs/CELL/ARM-RUN.json. Retries twice on an error reply.
R=$1; clean=$2; cell=$3; name=$4; model=$5
mkdir -p $R/runs/$cell; cd $clean || exit 1
[ -z "$(ls -A .)" ] || echo "$(date +%T) WARN $clean is not empty: $(ls -A . | tr '\n' ' ')"
out=$R/runs/$cell/$name.json
ok() { python3 -c "import json,sys; j=json.load(open('$out')); sys.exit(0 if not j.get('is_error') and j.get('result','').count('## P')>=4 else 1)" 2>/dev/null; }
[ -s $out ] && ok && { echo "$(date +%T) skip $cell/$name"; exit 0; }
for try in 1 2 3; do
  claude -p --model $model --setting-sources "" --tools "" --no-session-persistence --output-format json \
    < $R/prompts/$cell/$name.txt > $out 2> $R/runs/$cell/$name.err
  rc=$?
  if ok; then echo "$(date +%T) ok $cell/$name try $try"; exit 0; fi
  echo "$(date +%T) FAIL $cell/$name try $try rc $rc"; cp $out $out.try$try 2>/dev/null; sleep $((60*try))
done
exit 1
