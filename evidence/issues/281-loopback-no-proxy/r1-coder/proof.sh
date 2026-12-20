#!/bin/sh
# #281 proof: proxy_cli.py in every mode, each in its own process. $1 = a git rev (its abx/abx is exported to a temp
# dir and put first on PYTHONPATH) or "branch" (the worktree's abx). Run from anywhere in the worktree.
cd "$(git rev-parse --show-toplevel)" || exit 2
here=evidence/issues/281-loopback-no-proxy/r1-coder
if [ "$1" = branch ]; then
  echo "# abx code: this worktree at $(git rev-parse --short HEAD) (+ uncommitted: $(git status --porcelain abx/abx | wc -l | tr -d ' ') files)"
  run() { env -u PYTHONPATH uv run -q --project abx python "$here/proxy_cli.py" "$1"; }
else
  tmp=$(mktemp -d "${TMPDIR:-/tmp}/abx-main.XXXXXX") && git archive "$1" abx/abx | tar -x -C "$tmp" || exit 2
  echo "# abx code: $1 = $(git rev-parse --short "$1"), exported to $tmp"
  run() { PYTHONPATH="$tmp/abx" uv run -q --project abx python "$here/proxy_cli.py" "$1"; }
fi
for mode in none 403 down system no_proxy; do
  run "$mode"
  echo
done
