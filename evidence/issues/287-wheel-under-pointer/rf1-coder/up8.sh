#!/bin/zsh
# upload R1-2 scenario (t_abx check 171) with the abx in $1, against a throwaway headless Chrome on 9395 and page server on 8845
A=$1; L=$2; N=${3:-5}
P=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/rf287/prof-up8-$L; H=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/rf287/home-up8-$L; rm -rf $P $H
python3 /Users/dphang/dev/agent-browser-wt/issue-287/stealth-check/server.py /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/rf287/www /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/rf287/probe-up8.jsonl 8845 & SRV=$!
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --remote-debugging-port=9395 --user-data-dir=$P --window-size=1200,800 --no-first-run about:blank >/dev/null 2>&1 & CH=$!
sleep 2
x() { ABX_PORT=9395 ABX_HOME=$H ABX_PROFILE=$P ABX_PACE=0 ABX_AGENT=up8 uv run --project $A abx "$@"; }
for i in $(seq 1 $N); do
  x open "http://127.0.0.1:8845/upload.html?tag=up8$i" >/dev/null
  r=$(x snapshot | grep -F 'StaticText "Cover letter"' | grep -o '\[e[0-9]*\]' | head -1 | tr -d '[]')
  echo "run $i ref=$r: $(x upload $r /private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/rf287/resume.txt 2>&1 | head -1)"
done
kill $CH $SRV
