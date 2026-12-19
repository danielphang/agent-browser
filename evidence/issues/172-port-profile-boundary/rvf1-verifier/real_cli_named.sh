#!/bin/zsh
# #172 rvf1 coder: a named profile with a relative "dir", real abx CLI from two cwds, one throwaway Chrome on 9335.
# Usage: real_cli_named.sh <branch tree> <scratch base>. Local stealth-check page only; kills the Chrome it started.
TREE=$1; BASE=$2; WWW=$TREE/stealth-check/www
listen() { lsof -nP -tiTCP:9335 -sTCP:LISTEN | head -1 }
H=$BASE/home; A=$BASE/repoA; B=$BASE/repoB; mkdir -p $H $A $B
echo '{"work": {"dir": "work-chrome", "port": 9335}}' > $H/profiles.json
echo "\$ git -C <tree> rev-parse HEAD"; git -C $TREE rev-parse HEAD
echo '$ cat <home>/profiles.json'; cat $H/profiles.json
echo "9335 listener before: $(listen || echo none)"
python3 -m http.server 8799 --bind 127.0.0.1 --directory "$WWW" >/dev/null 2>&1 &
WEB=$!; trap 'kill $WEB 2>/dev/null; pkill -f "user-data-dir=$BASE" 2>/dev/null' EXIT; sleep 1
echo "\$ (cd <repoA>; ABX_HOME=<home> ABX_PACE=0 abx --profile work open http://127.0.0.1:8799/fields.html)"
(cd $A; ABX_HOME=$H ABX_PACE=0 uv run -q --project $TREE/abx abx --profile work open http://127.0.0.1:8799/fields.html 2>&1); echo "exit=$?"
pid=$(listen)
echo "\$ ps -o command= -p <chrome pid> | tr ' ' '\\n' | grep user-data-dir"; ps -o command= -p $pid | tr ' ' '\n' | grep -- --user-data-dir
echo "expected:         --user-data-dir=<home>/work-chrome"
echo "\$ (cd <repoB>; ABX_HOME=<home> ABX_PACE=0 abx --profile work snapshot) | head -4"
(cd $B; ABX_HOME=$H ABX_PACE=0 uv run -q --project $TREE/abx abx --profile work snapshot > $BASE/snap.txt 2>&1); rc=$?
head -4 $BASE/snap.txt; echo "exit=$rc"
echo "\$ grep -c '^warning:' <repoB snapshot output>"; grep -c '^warning:' $BASE/snap.txt
echo "9335 listener pid unchanged after repoB: $([ "$(listen)" = "$pid" ] && echo yes || echo no)"
echo "\$ ls <home>/work-chrome | head -5"; ls $H/work-chrome | head -5
echo "\$ ls -A <repoA> <repoB>  # nothing written into either cwd"; ls -A $A $B
echo "\$ ls -d /work-chrome"; ls -d /work-chrome 2>&1
kill $pid; for i in {1..25}; do listen >/dev/null || break; sleep 0.2; done
echo "9335 listener after kill: $(listen || echo none)"
