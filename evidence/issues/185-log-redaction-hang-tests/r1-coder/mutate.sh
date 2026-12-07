#!/bin/sh
# Red runs for #185: remove each guarded block from abx/abx/cli.py, run the new tests, restore the file.
# Usage: sh mutate.sh <worktree root>. Prints each mutation's diff, the pytest output and its exit code.
root=${1:?worktree root}
cd "$root" || exit 2
git diff --quiet -- abx/abx/cli.py || { echo "abx/abx/cli.py has local changes; refusing"; exit 2; }
for m in redaction:661,662 timeout-branch:213,215; do
  name=${m%%:*}; lines=${m#*:}
  echo "===== mutation $name: delete abx/abx/cli.py lines $lines (HEAD $(git rev-parse --short HEAD))"
  sed -i '' "${lines}d" abx/abx/cli.py
  git diff -- abx/abx/cli.py
  (cd abx && uv run pytest -q -p no:cacheprovider tests/test_hung_page.py 2>&1)
  echo "pytest exit=$?"
  git checkout -- abx/abx/cli.py
done
echo "===== restored; cli.py clean: $(git diff --quiet -- abx/abx/cli.py && echo yes || echo NO)"
