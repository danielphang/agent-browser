#!/bin/bash
# #179 r1-verifier: `abx open` + `abx snapshot` exit codes on the issue's local stand-ins and the verifier's, under one
# abx tree, against a throwaway headed Chrome that abx launches itself (port 9387, scratch profile; never 9222).
# Usage: cli-proof.sh <abx project dir> <label> <www dir> <scratch dir>
ABX=$1; LABEL=$2; WWW=$3; SCR=$4; WEB=8788
export ABX_PORT=9387 ABX_PROFILE=$SCR/prof ABX_HOME=$SCR/home-$LABEL ABX_PACE=0 ABX_AGENT=v179
mkdir -p "$ABX_PROFILE" "$ABX_HOME"
echo "== $LABEL: abx at $ABX ($(git -C "$ABX" rev-parse --short HEAD 2>/dev/null || echo 'git archive 53960da'))"
for p in badge-hidden.html badge-shown.html shadow-inproc.html shadow-oopif.html "vendorframe.html?root=closed" \
         "vendorframe.html?hide=above" "vendorframe.html?hide=visibility" "navvendor.html?hide=visibility" dupurl.html \
         fixedright.html; do
  for cmd in open snapshot; do
    if [ $cmd = open ]; then out=$(uv run -q --project "$ABX" abx open "http://127.0.0.1:$WEB/$p" 2>&1); else
      out=$(uv run -q --project "$ABX" abx snapshot 2>&1); fi
    code=$?
    printf '%-34s %-8s exit=%s  %s\n' "$p" "$cmd" "$code" "$(echo "$out" | grep -m1 -E '^(challenge|error)' || echo "$out" | head -1)"
  done
done
