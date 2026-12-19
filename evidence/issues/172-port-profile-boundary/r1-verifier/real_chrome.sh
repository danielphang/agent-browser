#!/bin/zsh
# #172 verifier: branch abx launches a throwaway Chrome on 9335 with a relative ABX_PROFILE (and then an empty one)
# from a scratch cwd, opens a local stealth-check page, and we read Chrome's argv (ps), cwd (lsof) and where the
# profile landed. Usage: real_chrome.sh <branch tree> <scratch base>. Never 9222, never a real profile.
TREE=$1; BASE=$2; WWW=$TREE/stealth-check/www
python3 -m http.server 8799 --bind 127.0.0.1 --directory "$WWW" >/dev/null 2>&1 &
WEB=$!
trap 'kill $WEB 2>/dev/null' EXIT
sleep 1
run_case() {  # $1 label, $2 ABX_PROFILE value, $3 cwd
  local label=$1 prof=$2 cwd=$3 H=$(mktemp -d $BASE/home-XXXX)
  echo "=== $label: cwd=$cwd ABX_PROFILE='$prof' ABX_PORT=9335"
  echo "\$ (cd $cwd; ABX_HOME=<scratch> ABX_PORT=9335 ABX_PROFILE='$prof' abx open http://127.0.0.1:8799/fields.html)"
  (cd $cwd; ABX_HOME=$H ABX_PORT=9335 ABX_PROFILE=$prof uv run -q --project $TREE/abx abx open http://127.0.0.1:8799/fields.html 2>&1); echo "exit=$?"
  (cd $cwd; ABX_HOME=$H ABX_PORT=9335 ABX_PROFILE=$prof uv run -q --project $TREE/abx abx snapshot 2>&1 | head -5); echo "snapshot exit=$pipestatus[1]"
  local pid=$(lsof -nP -tiTCP:9335 -sTCP:LISTEN | head -1)
  echo "\$ ps -o command= -p $pid"; ps -o command= -p $pid
  echo "\$ lsof -a -d cwd -p $pid"; lsof -a -d cwd -p $pid | tail -1
  echo "\$ ls <cwd> (profile files land here?)"; ls $cwd | head -12
  echo "\$ ls -d /relprof"; ls -d /relprof 2>&1
  kill $pid; for i in {1..25}; do lsof -nP -tiTCP:9335 -sTCP:LISTEN >/dev/null || break; sleep 0.2; done
  echo "chrome on 9335 after kill: $(lsof -nP -tiTCP:9335 -sTCP:LISTEN || echo none)"
}
C1=$(mktemp -d $BASE/cwd-rel-XXXX); C2=$(mktemp -d $BASE/cwd-empty-XXXX)
run_case "relative profile" relprof $C1
echo "\$ ls $C1/relprof"; ls $C1/relprof | head -8
run_case "empty profile" "" $C2
