#!/bin/bash
# #179 rf2-coder (rf1-coder's script, ports overridable by ABX_PORT and WEB): `abx open` + `abx snapshot` exit codes on local stand-ins under one abx tree, against a throwaway
# headed Chrome that abx launches itself (port 9387, scratch profile; never 9222). A local server must serve <www> on
# 127.0.0.1:8788. Same commands as r1-verifier/cli-proof.sh, with the page list given on the command line.
# Usage: cli-proof.sh <abx project dir> <label> <scratch dir> <page>...
ABX=$1; LABEL=$2; SCR=$3; shift 3; WEB=${WEB:-8788}
export ABX_PORT=${ABX_PORT:-9387} ABX_PROFILE=$SCR/prof ABX_HOME=$SCR/home-$LABEL ABX_PACE=0 ABX_AGENT=v179
mkdir -p "$ABX_PROFILE" "$ABX_HOME"
echo "== $LABEL: abx at $ABX ($(git -C "$ABX" rev-parse --short HEAD 2>/dev/null || echo 'git archive'))"
for p in "$@"; do
  for cmd in open snapshot; do
    if [ $cmd = open ]; then out=$(uv run -q --project "$ABX" abx open "http://127.0.0.1:$WEB/$p" 2>&1); else
      out=$(uv run -q --project "$ABX" abx snapshot 2>&1); fi
    code=$?
    printf '%-40s %-8s exit=%s  %s\n' "$p" "$cmd" "$code" "$(echo "$out" | grep -m1 -E '^(challenge|error)' || echo "$out" | head -1)"
  done
done
