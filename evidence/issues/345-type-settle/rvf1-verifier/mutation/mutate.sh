#!/bin/bash
# usage: mutate.sh <scratch dir>; rewrites cli.py:668 (type --settle's settle call), runs the lever, restores.
cd "$1/abx"; export PYTHONDONTWRITEBYTECODE=1
for m in "settle(nav_s=1.5)" "settle()" "settle(nav_s=0.6)" "settle(nav_s=1.0)"; do
  sed -i '' "668s/await self\.settle([^)]*)/await self.$m/" abx/cli.py
  find . -name __pycache__ -prune -exec rm -rf {} +
  echo "## cli.py:668 = $(sed -n 668p abx/cli.py | sed 's/^ *//')"
  rm -f "$1/polls-$m.jsonl"
  RVF1_OUT="$1/polls-$m.jsonl" uv run pytest -q -p no:randomly -p no:cacheprovider tests/test_zz_rvf1v.py -rf 2>&1 > "$1/run-$m.txt"
  tail -1 "$1/run-$m.txt" | sed 's/^/  summary: /'
  for c in "test_new\[1250-" "test_new\[1500-" "test_old900\["; do
    echo "  failed $c: $(grep -c "^FAILED tests/test_zz_rvf1v.py::$c" "$1/run-$m.txt")/${RVF1_N:-300}"
  done
done
sed -i '' "668s/await self\.settle([^)]*)/await self.settle(nav_s=1.5)/" abx/cli.py
echo "## restored: $(sed -n 668p abx/cli.py | sed 's/^ *//')"
