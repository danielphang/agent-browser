#!/bin/sh
# #281 against a real throwaway Chrome: http_proxy/https_proxy name a closed port, no no_proxy. The branch launches
# Chrome on a throwaway profile and drives the local probe page; then main's abx runs against that same, healthy Chrome.
# Local only: probe page from stealth-check/www on 127.0.0.1:$WWW, Chrome on 127.0.0.1:$PORT. $1 = scratch dir.
cd "$(git rev-parse --show-toplevel)" || exit 2
scratch=$1; PORT=9347; WWW=8793
dead=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
mkdir -p "$scratch/main" && git archive origin/main abx/abx | tar -x -C "$scratch/main"
export ABX_HOME="$scratch/home" ABX_PORT=$PORT ABX_PROFILE="$scratch/profile" ABX_AGENT=p281
export http_proxy="http://127.0.0.1:$dead" https_proxy="http://127.0.0.1:$dead"
unset no_proxy NO_PROXY ABX_PROFILE_NAME
python3 -m http.server "$WWW" --bind 127.0.0.1 --directory stealth-check/www >/dev/null 2>&1 &
www=$!
sleep 0.5
branch() { env -u PYTHONPATH uv run -q --project abx python -c 'import sys; from abx.cli import main; main(sys.argv[1:])' "$@"; }
main_abx() { PYTHONPATH="$scratch/main/abx" uv run -q --project abx python -c 'import sys, abx; print("# main code:", abx.__file__, file=sys.stderr); from abx.cli import main; main(sys.argv[1:])' "$@"; }
step() { label=$1; shift; echo "\$ [$label] abx $*"; t0=$(python3 -c 'import time; print(time.time())'); "$@"; rc=$?; python3 -c "import time; print(f'exit=$rc after {time.time()-$t0:.1f}s')"; }
echo "# http_proxy=$http_proxy (closed port) https_proxy=$https_proxy no_proxy unset; ABX_PORT=$PORT; profile $ABX_PROFILE"
echo "# branch code: $(git rev-parse --short HEAD); main code: $(git rev-parse --short origin/main)"
step branch branch open "http://127.0.0.1:$WWW/index.html" 2>&1 | sed -n '1,3p;$p'
step branch branch snapshot 2>&1 | sed -n '1,2p;$p'
echo "# Chromes on the profile after the branch: $(pgrep -f "MacOS/Google Chrome .*--user-data-dir=$ABX_PROFILE " | tr '\n' ' ')"
step main main_abx snapshot 2>&1 | sed -n '1,3p;$p'
echo "# Chromes on the profile after main: $(pgrep -f "MacOS/Google Chrome .*--user-data-dir=$ABX_PROFILE " | tr '\n' ' ')"
step branch branch snapshot 2>&1 | sed -n '1,2p;$p'
pids=$(pgrep -f "user-data-dir=$ABX_PROFILE")
[ -n "$pids" ] && kill $pids
kill $www
sleep 1
echo "# cleanup: Chrome processes left on the profile: $(pgrep -f "user-data-dir=$ABX_PROFILE" | wc -l | tr -d ' ')"
