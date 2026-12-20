#!/bin/sh
# Apply one fixture mutant, run check_slider on lane A2's spare ports, restore the fixture.
# Usage (from the worktree root): sh evidence/issues/357-slider-journey/r1-coder/mutate.sh <name>
E=evidence/issues/357-slider-journey/r1-coder
lsappinfo info -only bundleid "$(lsappinfo front)" > "$E/screen-state-mutation-$1.txt"
sysctl -n vm.loadavg > "$E/loadavg-mutation-$1.txt"
patch -p0 < "$E/mutation-$1.diff" || exit 2
echo "\$ patch -p0 < $E/mutation-$1.diff; ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8881 ABX_IT_BASE=\$TMPDIR/abx-it-357 uv run --project abx python $E/run_check.py . check_slider"
ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8881 ABX_IT_BASE="$TMPDIR/abx-it-357" uv run --project abx python "$E/run_check.py" . check_slider 2>&1
echo "[exit $?]"
git checkout -- stealth-check/www/slider.html
git diff --exit-code -- stealth-check/www/slider.html && echo "fixture restored"
