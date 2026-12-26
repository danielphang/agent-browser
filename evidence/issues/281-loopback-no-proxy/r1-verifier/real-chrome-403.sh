#!/bin/sh
# #281 verifier: a real throwaway Chrome while http_proxy/https_proxy name a LIVE proxy that refuses every request and
# logs it (the coder's real-Chrome run used a closed port). The branch launches Chrome on a throwaway profile and drives
# local probe pages through open / snapshot / text / click / back; then main's abx runs against the same healthy
# Chrome; then the branch again. Local only: stealth-check/www on 127.0.0.1:$WWW, Chrome on 127.0.0.1:$PORT.
# $1 = scratch dir.
cd "$(git rev-parse --show-toplevel)" || exit 2
here=evidence/issues/281-loopback-no-proxy/r1-verifier
scratch=$1; PORT=9348; WWW=8794
free() { python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])'; }
PROXY=$(free)
rm -rf "$scratch" && mkdir -p "$scratch/main" && git archive origin/main abx/abx | tar -x -C "$scratch/main"
plog="$scratch/proxy.log"; : > "$plog"
export ABX_HOME="$scratch/home" ABX_PORT=$PORT ABX_PROFILE="$scratch/profile" ABX_AGENT=v281
export http_proxy="http://127.0.0.1:$PROXY" https_proxy="http://127.0.0.1:$PROXY"
unset no_proxy NO_PROXY ABX_PROFILE_NAME
python3 "$here/refusing_proxy.py" "$PROXY" "$plog" & proxy=$!
python3 -m http.server "$WWW" --bind 127.0.0.1 --directory stealth-check/www >/dev/null 2>&1 & www=$!
sleep 0.5
echo "# proxy check (curl through it, expect 403 and one logged line): $(curl -s -o /dev/null -w '%{http_code}' -x "$http_proxy" http://127.0.0.1:$WWW/index.html)"
echo "# http_proxy=$http_proxy https_proxy=$https_proxy (live, refuses all); no_proxy unset; ABX_PORT=$PORT; profile $ABX_PROFILE"
echo "# branch code: $(git rev-parse --short HEAD); main code: $(git rev-parse --short origin/main) at $scratch/main"
branch() { env -u PYTHONPATH uv run -q --project abx python -c 'import sys; from abx.cli import main; main(sys.argv[1:])' "$@"; }
main_abx() { PYTHONPATH="$scratch/main/abx" uv run -q --project abx python -c 'import sys, abx; print("# main code:", abx.__file__, file=sys.stderr); from abx.cli import main; main(sys.argv[1:])' "$@"; }
step() { label=$1; shift; echo "\$ [$label] $*"; t0=$(python3 -c 'import time; print(time.time())'); out=$("$@" 2>&1); rc=$?; echo "$out" | sed -n '1,4p'; python3 -c "import time; print(f'exit=$rc after {time.time()-$t0:.1f}s')"; echo "# proxy log lines so far: $(wc -l < "$plog" | tr -d ' ')"; }
: > "$plog"
step branch branch open "http://127.0.0.1:$WWW/index.html"
step branch branch snapshot
step branch branch text
ref=$(branch snapshot 2>&1 | grep -m1 -oE 'link .*\[e[0-9]+\]|\[e[0-9]+\].*link' | grep -oE 'e[0-9]+' | head -1)
echo "# first link ref on index.html: ${ref:-none}"
[ -n "$ref" ] && step branch branch click "$ref"
step branch branch back
echo "# Chromes on the profile after the branch: $(pgrep -f "MacOS/Google Chrome .*--user-data-dir=$ABX_PROFILE " | tr '\n' ' ')"
step main main_abx snapshot
echo "# Chromes on the profile after main: $(pgrep -f "MacOS/Google Chrome .*--user-data-dir=$ABX_PROFILE " | tr '\n' ' ')"
step branch branch snapshot
echo "# proxy log (every request the proxy received since the curl check):"
sed 's/^/    /' "$plog"
pids=$(pgrep -f "user-data-dir=$ABX_PROFILE")
[ -n "$pids" ] && kill $pids
kill $www $proxy
sleep 1
echo "# cleanup: Chrome processes left on the profile: $(pgrep -f "user-data-dir=$ABX_PROFILE" | wc -l | tr -d ' ')"
