#!/bin/bash
# usage: mutate.sh <clone> ; runs the repeat test 500x per case under each settle call at cli.py:668
cd "$1/abx"
export PYTHONDONTWRITEBYTECODE=1
for m in "settle(nav_s=1.5)" "settle()" "settle(nav_s=0.6)" "settle(nav_s=1.0)" "settle(nav_s=1.2)"; do
  sed -i '' "668s/await self\.settle([^)]*)/await self.$m/" abx/cli.py
  find . -name __pycache__ -prune -exec rm -rf {} +
  echo "## cli.py:668 = $(sed -n 668p abx/cli.py | sed 's/^ *//')"
  uv run pytest -q -p no:randomly tests/test_zz_repeat345.py 2>&1 | grep -E "^FAILED|passed|failed" | sed -E 's/^FAILED tests\/test_zz_repeat345.py::(test_[a-z_0-9]+)\[([^]]*)\].*/\1 \2/' | awk '/^test_/{split($2,a,"-"); key=$1" "(NF>1 && $1=="test_late" ? a[1] : "900"); c[key]++; next} {print "  summary: "$0} END{for(k in c) print "  failed runs: "k": "c[k]"/500"}'
done
sed -i '' "668s/await self\.settle([^)]*)/await self.settle(nav_s=1.5)/" abx/cli.py
echo "## restored: $(sed -n 668p abx/cli.py | sed 's/^ *//')"
