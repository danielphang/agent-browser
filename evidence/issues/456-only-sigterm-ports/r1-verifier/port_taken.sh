#!/bin/zsh
# #456 r1 verifier: hold each of the run's ten web ports in turn, at 127.0.0.1 and at ::1, and start t_abx.py.
# usage: port_taken.sh <tree root> <scratch base> [cdp port] [web port]
# Prints, per case: the held address, the harness's SETUP line, its exit code and seconds, whether the CDP port
# listens afterwards, any Chrome with the scratch folder on its command line, and the transcript files under the base.
root=$1 base=$2 cdp=${3:-9341} web=${4:-8781}
cd $root
for host in 127.0.0.1 ::1; do
  for off in 0 1 2 3 4 5 6 7 8 9; do
    port=$((web + off))
    python3 -c "import socket,sys,time; fam=socket.AF_INET6 if ':' in sys.argv[1] else socket.AF_INET; s=socket.create_server((sys.argv[1], int(sys.argv[2])), family=fam); print('held', flush=True); time.sleep(60)" $host $port > /dev/null &
    holder=$!
    for i in {1..50}; do lsof -nP -a -p $holder -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1 && break; sleep 0.1; done
    echo "# held [$host]:$port by pid $holder: $(lsof -nP -a -p $holder -iTCP:$port -sTCP:LISTEN 2>/dev/null | tail -1 | awk '{print $1, $9}')"
    t0=$(date +%s)
    ABX_IT_CDP_PORT=$cdp ABX_IT_WEB_PORT=$web ABX_IT_BASE=$base uv run --project abx python stealth-check/t_abx.py 2>&1 | grep -v '^run dir'
    rc=${pipestatus[1]}
    echo "exit=$rc after $(( $(date +%s) - t0 )) s; cdp $cdp listening: $(lsof -nP -iTCP:$cdp -sTCP:LISTEN 2>/dev/null | tail -n +2 | wc -l | tr -d ' '); chrome with $base: $(pgrep -f "user-data-dir=$base" | wc -l | tr -d ' '); transcript files: $(find $base -name 'transcript*' 2>/dev/null | wc -l | tr -d ' ')"
    kill $holder; wait $holder 2>/dev/null
  done
done
