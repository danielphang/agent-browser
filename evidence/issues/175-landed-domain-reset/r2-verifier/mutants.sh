#!/bin/bash
# Mutants of the fix wave (3d9856d) on a git-archive copy of HEAD's abx; each must fail the unit suite's pace/status tests.
# usage: mutants.sh <worktree> <scratch>
W=$1; S=$2; set -u
run() {  # name, file, python-replace old, new
  rm -rf "$S/mut" && mkdir -p "$S/mut" && git -C "$W" archive HEAD abx | tar -x -C "$S/mut"
  python3 - "$S/mut/abx/abx/$2" "$3" "$4" <<'PY'
import sys; p, old, new = sys.argv[1:]; s = open(p).read(); assert s.count(old) == 1, old; open(p, "w").write(s.replace(old, new))
PY
  out=$(cd "$S/mut/abx" && uv run pytest -q tests/test_pace.py tests/test_status.py 2>&1 | tail -15)
  echo "=== mutant: $1"; echo "$out" | grep -E '^(FAILED|[0-9]+ (passed|failed))|failed|passed' | tail -6
  echo "$out" | grep -q failed && echo "KILLED" || echo "SURVIVED"
}
run "no open clause"            pace.py 'if kind == "open":' 'if False:'
run "open clause for every act" pace.py 'if kind == "open":' 'if True:'
run "kind not passed to response" cli.py 'self.pacer.response(self.domain, status, domain, kind)' 'self.pacer.response(self.domain, status, domain)'
run "kind not passed to check_status" cli.py 'await self.check_status(doc, kind)' 'await self.check_status(doc)'
run "open pops landed only via domain swap" pace.py 'streak.pop(domain, None)' 'streak.pop(landed_domain or domain, None)'
