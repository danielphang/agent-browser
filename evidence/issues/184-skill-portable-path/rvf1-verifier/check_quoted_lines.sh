#!/bin/sh
# Verifier rvf1 for #184 RV1. Independent of rvf1-coder/run_setup_lines.py.
# Usage: sh check_quoted_lines.sh <checkout> <git rev> <work dir>
# Extracts SKILL.md at <rev>, copies the checkout's HEAD tree to "<work>/<rev>/Path With Space/agent-browser"
# with that SKILL.md, pulls each setup line out of SKILL.md with sed (text between backticks), fills
# <this skill's directory> with the copy's .claude/skills/browser link and <root> with the copy root,
# replaces … with --help, and runs it in a fresh sh from /. uv tool install goes to a scratch UV_TOOL_DIR.
set -u
co=$1; rev=$2; work=$3
root="$work/$rev/Path With Space/agent-browser"
mkdir -p "$root"
git -C "$co" archive HEAD | tar -x -C "$root"
git -C "$co" show "$rev:skills/browser/SKILL.md" > "$root/skills/browser/SKILL.md"
skilldir="$root/.claude/skills/browser"
echo "rev=$rev  root=$root"
echo "skill dir is a link: $(test -L "$skilldir" && echo "yes, to $(readlink "$skilldir")")"
fail=0
for pat in 'realpath [^`]*' 'uv run --project [^`]*<root>[^`]*' 'uv tool install --editable [^`]*'; do
  line=$(grep -o "\`$pat\`" "$root/skills/browser/SKILL.md" | head -1 | tr -d '`')
  # fill placeholders with python to avoid sed escaping of the path
  cmd=$(LINE="$line" SD="$skilldir" RT="$root" python3 -I -c 'import os;l=os.environ["LINE"];print(l.replace("<this skill'"'"'s directory>",os.environ["SD"]).replace("<root>",os.environ["RT"]).replace("…","--help"))')
  echo
  echo "# SKILL.md line: $line"
  echo "\$ $cmd"
  out=$(cd / && UV_TOOL_DIR="$work/$rev/tools" UV_TOOL_BIN_DIR="$work/$rev/bin" sh -c "$cmd" 2>&1); rc=$?
  echo "$out" | head -6
  echo "[exit $rc]"
  [ $rc -eq 0 ] || fail=1
  case "$line" in realpath*) [ "$out" = "$root" ] && echo "prints copy root: yes" || { echo "prints copy root: NO"; fail=1; } ;; esac
done
if [ -x "$work/$rev/bin/abx" ]; then echo; echo "\$ <scratch bin>/abx --help"; "$work/$rev/bin/abx" --help 2>&1 | head -1; echo "[exit $?]"; fi
echo; [ $fail -eq 0 ] && echo "RESULT $rev: all 3 lines exit 0" || echo "RESULT $rev: some line failed"
exit $fail
