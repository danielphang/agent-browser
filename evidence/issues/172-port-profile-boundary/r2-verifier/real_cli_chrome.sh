#!/bin/zsh
# #172 r2 verifier: real abx CLI at the branch head (and main for the ABX_PORT case only).
# Usage: real_cli_chrome.sh <branch tree> <main tree> <scratch base>. Throwaway port 9335 only, local stealth-check page.
TREE=$1; MAIN=$2; BASE=$3; WWW=$TREE/stealth-check/www
listen() { lsof -nP -tiTCP:9335 -sTCP:LISTEN | head -1 }
H=$(mktemp -d $BASE/home-XXXX); echo '{"blank": {"dir": "", "port": 9335}}' > $H/profiles.json
C0=$(mktemp -d $BASE/cwd-empty-XXXX)
echo "=== 1. empty profile dir (rf1 fix of V1), branch, from an empty scratch cwd, ABX_PORT=9335"
echo "9335 listener before: $(listen || true)"
for spec in "ABX_PROFILE=" "ABX_PROFILE_NAME=blank" "ABX_PROFILE_NAME=blank ABX_PROFILE="; do
  echo "\$ (cd <cwd-empty>; ABX_HOME=<scratch> ABX_PORT=9335 $spec abx snapshot)"
  (cd $C0; env ABX_HOME=$H ABX_PORT=9335 ${=spec} uv run -q --project $TREE/abx abx snapshot 2>&1); echo "exit=$?"
done
echo "\$ (cd <cwd-empty>; ABX_HOME=<scratch> ABX_PORT=9335 abx --profile blank snapshot)"
(cd $C0; ABX_HOME=$H ABX_PORT=9335 uv run -q --project $TREE/abx abx --profile blank snapshot 2>&1); echo "exit=$?"
echo "9335 listener after: $(listen || echo none)"
echo "\$ ls -A <cwd-empty> | wc -l"; ls -A $C0 | wc -l
echo
echo "=== 2. non-numeric ABX_PORT, main vs branch"
for t in MAIN TREE; do for v in 92x2 ""; do
  echo "\$ [$t] ABX_HOME=<scratch> ABX_PORT='$v' abx snapshot"
  (cd $C0; ABX_HOME=$H ABX_PORT=$v uv run -q --project ${(P)t}/abx abx snapshot > $BASE/out.txt 2>&1); rc=$?
  tail -3 $BASE/out.txt; echo "exit=$rc"
done; done
echo
echo "=== 3. relative ABX_PROFILE reaches a real throwaway Chrome as an absolute dir (branch)"
python3 -m http.server 8799 --bind 127.0.0.1 --directory "$WWW" >/dev/null 2>&1 &
WEB=$!; trap 'kill $WEB 2>/dev/null' EXIT; sleep 1
C1=$(mktemp -d $BASE/cwd-rel-XXXX)
echo "\$ (cd <cwd-rel>; ABX_HOME=<scratch> ABX_PORT=9335 ABX_PROFILE=relprof abx open http://127.0.0.1:8799/fields.html)"
(cd $C1; ABX_HOME=$H ABX_PORT=9335 ABX_PROFILE=relprof uv run -q --project $TREE/abx abx open http://127.0.0.1:8799/fields.html 2>&1); echo "exit=$?"
(cd $C1; ABX_HOME=$H ABX_PORT=9335 ABX_PROFILE=relprof uv run -q --project $TREE/abx abx snapshot 2>&1 | head -4); echo "snapshot exit=$pipestatus[1]"
pid=$(listen)
echo "\$ ps -o command= -p <chrome pid> | tr ' ' '\\n' | grep user-data-dir"; ps -o command= -p $pid | tr ' ' '\n' | grep -- --user-data-dir
echo "expected:         --user-data-dir=<cwd-rel>/relprof"
echo "\$ lsof -a -d cwd -p <chrome pid>"; lsof -a -d cwd -p $pid | tail -1 | awk '{print $NF}'
echo "\$ ls <cwd-rel>/relprof | head -5"; ls $C1/relprof | head -5
echo "\$ ls -d /relprof"; ls -d /relprof 2>&1
kill $pid; for i in {1..25}; do listen >/dev/null || break; sleep 0.2; done
echo "9335 listener after kill: $(listen || echo none)"
