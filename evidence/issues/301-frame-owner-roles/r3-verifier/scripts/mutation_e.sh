#!/bin/bash
# r3 verifier, #301: after rf2 made the image <object> stub untyped, is FRAMES_SEEN_JS's image-type clause still pinned?
# argv: a scratch copy of the branch's abx/ folder. Replaces `!f.type?.startsWith('image/')` with `true`, runs test_frames.py.
A=$1; cp "$A/abx/page.py" "$A/page.py.orig"
python3 - "$A/abx/page.py" <<'PY'
import sys; p = sys.argv[1]; s = open(p).read(); old = "!f.type?.startsWith('image/')"
assert s.count(old) == 1; open(p, "w").write(s.replace(old, "true"))
PY
grep -n "&& true && " "$A/abx/page.py"
(cd "$A" && uv run -q pytest -q -p no:cacheprovider tests/test_frames.py 2>&1 | grep -E "^FAILED|passed|failed")
cp "$A/page.py.orig" "$A/abx/page.py"; rm "$A/page.py.orig"
