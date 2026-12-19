#!/usr/bin/env bash
# Run abx/tests/test_skill_act_list.py against copies of the repo, one per case.
# Usage: mutate.sh <repo> <empty-work-dir> [case ...]   (default: every case)
# Each copy is `git archive <rev> abx skills` plus the test file from <repo>'s working tree, with one edit applied.
set -u
repo=$1 work=$2; shift 2
test=abx/tests/test_skill_act_list.py
skill=skills/browser/SKILL.md
cli=abx/abx/cli.py

case_args() {
  case $1 in
    control)         echo "HEAD - -" ;;
    b4c1679)         echo "b4c1679 - -" ;;
    drop-name)       echo "HEAD $skill s/(Every act command \(\`[^\`]*)select (.*)/\$1\$2/" ;;
    swap-order)      echo "HEAD $skill s/(Every act command \(\`[^\`]*)type select /\$1select type /" ;;
    new-act-command) echo "HEAD $cli s/^( +)sub\.add_parser\(\"back\".*\n/\$&\$1sub.add_parser(\"reload\", help=\"reload the page\", parents=[act])\n/m" ;;
    reword)          echo "HEAD $skill s/Every act command \(/Each act command (/" ;;
    *) echo "unknown case $1" >&2; return 1 ;;
  esac
}

[ $# -eq 0 ] && set -- control b4c1679 drop-name swap-order new-act-command reword
for name in "$@"; do
  read -r rev file expr <<<"$(case_args "$name")" || exit 2
  dir=$(mktemp -d "$work/$name.XXXX")
  git -C "$repo" archive "$rev" abx skills | tar -x -C "$dir"
  cp "$repo/$test" "$dir/$test"
  echo "== case $name: git archive $rev ($(git -C "$repo" rev-parse --short "$rev")) + $test from the working tree"
  if [ "$file" != - ]; then
    perl -0pi -e "$expr" "$dir/$file"
    git -C "$repo" show "$rev:$file" | diff -u --label "$rev:$file" --label "mutated:$file" - "$dir/$file"
  fi
  (cd "$dir/abx" && uv run -q python -c 'import abx.cli; print("abx.cli from:", abx.cli.__file__)' \
     && uv run -q pytest -vv -p no:cacheprovider tests/test_skill_act_list.py)
  echo "exit=$?"
  echo
done
