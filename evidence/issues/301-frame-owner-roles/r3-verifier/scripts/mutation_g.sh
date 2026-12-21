#!/bin/bash
# r3 verifier, #301: does a test now pin FRAMES_SEEN_JS's <object> clause `? f.contentWindow` (R2-1)?
# argv: a scratch copy of the branch's abx/ folder (git archive HEAD abx), and test_frames.py as of f754dd40 (before rf2).
# Runs all of tests/test_frames.py four ways: {HEAD test, f754dd40 test} x {clause kept, clause replaced by `? true`}.
A=$1; OLDTEST=$2
cp "$A/abx/page.py" "$A/page.py.orig"; cp "$A/tests/test_frames.py" "$A/test_frames.head"
run() { echo "## $1"; (cd "$A" && uv run -q pytest -q -p no:cacheprovider tests/test_frames.py 2>&1 | grep -E "^FAILED|passed|failed"); }
mutate() { python3 - "$A/abx/page.py" <<'PY'
import sys; p = sys.argv[1]; s = open(p).read(); old = "? f.contentWindow"
assert s.count(old) == 1, s.count(old); open(p, "w").write(s.replace(old, "? true"))
PY
}
grep -n "^IMAGE_OBJECT" "$A/tests/test_frames.py"
run "HEAD test_frames.py, page.py unmutated"
mutate; grep -n "? true" "$A/abx/page.py"
run "HEAD test_frames.py, mutation G (\`? f.contentWindow\` -> \`? true\`)"
cp "$OLDTEST" "$A/tests/test_frames.py"; grep -n "^IMAGE_OBJECT" "$A/tests/test_frames.py"
run "f754dd40 test_frames.py (before rf2), mutation G"
cp "$A/page.py.orig" "$A/abx/page.py"
run "f754dd40 test_frames.py, page.py unmutated"
cp "$A/test_frames.head" "$A/tests/test_frames.py"; rm "$A/page.py.orig" "$A/test_frames.head"
