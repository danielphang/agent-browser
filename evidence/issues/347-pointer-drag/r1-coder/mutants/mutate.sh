#!/bin/zsh
# Usage: mutate.sh <worktree> <scratch dir> <name> <file> <python replace script: old ||| new>
# Copies abx/, stealth-check/ and skills/ of the worktree into <scratch dir>/<name>, makes one text replacement in
# <file> there (it must match exactly once), saves the diff, and runs check_drag alone on lane A's ports 9341/8781.
set -u
wt=$1 scratch=$2 name=$3 file=$4 old=$5 new=$6
out=$wt/evidence/issues/347-pointer-drag/r1-coder/mutants
copy=$scratch/$name
rm -rf $copy && mkdir -p $copy
rsync -a --exclude .venv --exclude __pycache__ $wt/abx $wt/stealth-check $wt/skills $copy/
OLD=$old NEW=$new python3 - $copy/$file <<'PY'
import os, sys
p = sys.argv[1]; s = open(p).read(); old, new = os.environ["OLD"], os.environ["NEW"]
assert s.count(old) == 1, f"{old!r} found {s.count(old)} times"
open(p, "w").write(s.replace(old, new))
PY
(cd $scratch && diff -u $wt/$file $copy/$file) > $out/$name.diff
lsappinfo info -only bundleid "$(lsappinfo front)" > $out/screen-state-$name.txt
sysctl -n vm.loadavg > $out/loadavg-$name.txt
{
  echo "# mutant $name of HEAD $(git -C $wt rev-parse HEAD): $out/$name.diff"
  echo "\$ ABX_IT_CDP_PORT=9341 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=<scratch>/$name/it uv run --project <copy>/abx python run_check.py <copy> check_drag"
  ABX_IT_CDP_PORT=9341 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=$copy/it uv run --project $copy/abx python $wt/evidence/issues/347-pointer-drag/r1-coder/run_check.py $copy check_drag 2>&1
  echo "[exit $?]"
} > $out/$name.txt
grep -E "^(PASS|FAIL|SUMMARY)" $out/$name.txt | cut -c1-160
