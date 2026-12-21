#!/bin/zsh
# usage: probe.sh <variant dir> <label>; one throwaway Chrome on 9344, local server on 8789
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/rvf1
V=$1; L=$2; P=$S/run-$L
rm -rf $P; mkdir -p $P/profile $P/home
export ABX_PORT=9344 ABX_PROFILE=$P/profile ABX_HOME=$P/home ABX_PACE=0 ABX_AGENT=x
ab() { echo "\$ abx $*"; uv run --project $V/abx abx "$@"; echo "exit=$?"; }
ab open http://127.0.0.1:8789/doc.pdf
sleep 2
ab snapshot
ab text
echo "# state file snapshot.frames"
python3 -c "import json,sys; d=json.load(open('$P/home/agents/x.json')); print(json.dumps(d['snapshot'].get('frames',[]),indent=1))"
echo "# /json/list targets"
python3 -c "
import json,urllib.request
o=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for t in json.loads(o.open('http://127.0.0.1:9344/json/list',timeout=5).read()): print(t['type'],t['id'],t['url'])"
pkill -f "user-data-dir=$P/profile" ; sleep 1
