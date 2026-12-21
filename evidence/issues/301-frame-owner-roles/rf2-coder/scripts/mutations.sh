#!/bin/sh
# Run the rf1 tests in test_frames.py against each FRAMES_SEEN_JS mutation, then unmutated.
# argv: a copy of the branch's abx/ folder (it is mutated and restored), then mutation ids (default A..G).
abx=$1; shift
ids=${*:-A B C D E F G}
here=$(cd "$(dirname "$0")" && pwd)
cp "$abx/abx/page.py" "$abx/page.py.orig"
for m in $ids; do
  python3 "$here/mutate.py" "$abx/abx/page.py" "$m"
  (cd "$abx" && uv run pytest -q -p no:cacheprovider tests/test_frames.py -k "objects_show_images or objects_and_embeds_hold" 2>&1 | grep -E "^FAILED|passed|failed")
  cp "$abx/page.py.orig" "$abx/abx/page.py"
done
echo "## unmutated"
(cd "$abx" && uv run pytest -q -p no:cacheprovider tests/test_frames.py -k "objects_show_images or objects_and_embeds_hold" 2>&1 | grep -E "^FAILED|passed|failed")
rm "$abx/page.py.orig"
