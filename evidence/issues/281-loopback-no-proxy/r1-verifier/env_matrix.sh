#!/bin/sh
# #281 verifier: env_matrix.py over every proxy variant x {refusing, closed}, one process each.
# $1 = a git rev (its abx/abx is exported to a temp dir and put first on PYTHONPATH) or "branch" (the worktree's abx).
cd "$(git rev-parse --show-toplevel)" || exit 2
here=evidence/issues/281-loopback-no-proxy/r1-verifier
if [ "$1" = branch ]; then
  echo "# abx code: worktree at $(git rev-parse --short HEAD) (uncommitted files in abx/abx: $(git status --porcelain abx/abx | wc -l | tr -d ' '))"
  run() { env -u PYTHONPATH uv run -q --project abx python "$here/env_matrix.py" "$@"; }
else
  tmp=$(mktemp -d "${TMPDIR:-/tmp}/abx-v281.XXXXXX") && git archive "$1" abx/abx | tar -x -C "$tmp" || exit 2
  echo "# abx code: $1 = $(git rev-parse --short "$1"), exported to $tmp"
  run() { PYTHONPATH="$tmp/abx" uv run -q --project abx python "$here/env_matrix.py" "$@"; }
fi
echo "# websockets $(uv run -q --project abx python -c 'import websockets; print(websockets.__version__)')"
for variant in lower upper http_only https_only ws_only all_socks; do
  for kind in refusing closed; do
    run "$variant" "$kind" 2>&1
    echo
  done
done
