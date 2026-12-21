#!/bin/bash
# Wall time of `abx scroll down 600` (no hover) on bigpanel.html and midfield.html after `type 12`, main against the
# branch, 5 fresh loads each, headless Chrome on 9342 (up.sh). CODE_MAIN and CODE_BRANCH: abx project dirs.
SV=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c327
B=http://127.0.0.1:8790
for label in main branch; do
  CODE=$([ $label = main ] && echo "$CODE_MAIN" || echo "$CODE_BRANCH")
  HOMEDIR=$SV/home-$(echo "$CODE" | md5 | cut -c1-8)
  a() { ABX_PORT=9342 ABX_HOME=$HOMEDIR ABX_PROFILE=$SV/prof ABX_PACE=0 ABX_AGENT=c327 uv run -q --project "$CODE" abx "$@"; }
  for page in bigpanel midfield; do
    t=()
    for i in 1 2 3 4 5; do
      a open "$B/$page.html?tag=t$i" >/dev/null
      if [ $page = midfield ]; then a type "$(a snapshot | grep -F 'spinbutton "Guests"' | grep -oE '\[e[0-9]+\]' | tr -d '[]')" 12 >/dev/null; fi
      s=$(python3 -c 'import time; print(time.time())'); a scroll down 600 >/dev/null
      t+=("$(python3 -c "import time; print(round(time.time() - $s, 2))")")
    done
    echo "$label $page scroll down 600 wall s: ${t[*]}"
  done
done
