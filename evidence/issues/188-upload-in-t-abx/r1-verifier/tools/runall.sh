#!/bin/zsh
# Sequential integration runs (fixed ports: one t_abx at a time). Each: screen state, then the run, raw output saved.
E=/Users/dphang/dev/agent-browser-wt/issue-188/evidence/issues/188-upload-in-t-abx/r1-verifier
S=/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v188
WT=/Users/dphang/dev/agent-browser-wt/issue-188
run() { # name dir script
  lsappinfo info -only bundleid "$(lsappinfo front)" > $E/screen-state-$1.txt 2>&1
  { echo "\$ (cd $2) uv run --project abx python $3 --out $E/$1"; echo "# tree: $2"; date;
    (cd $2 && uv run --project abx python $3 --out $E/$1 2>&1); echo "[exit $?]"; date; } > $E/$1.txt 2>&1
}
run integration-branch $WT stealth-check/t_abx.py
run integration-main $S/main stealth-check/t_abx.py
run t_upload-main $S/main stealth-check/t_upload.py
run mutation-cover-fileok $S/mut1 stealth-check/t_abx.py
run mutation-style-fileok+cover-label-own $S/mut23 stealth-check/t_abx.py
echo ALL-DONE
