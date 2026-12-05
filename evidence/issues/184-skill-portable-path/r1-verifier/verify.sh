#!/bin/zsh
# r1 verifier for #184: run the setup SKILL.md documents, on a copy of <ref> at another path that contains a space.
# Usage: verify.sh <git ref> <label> <work dir>
# Each row prints PASS or FAIL. A row passes when the documented command starts abx from THIS copy
# (abx --help exits 0 and abx.__file__ is inside the copy).
set -u
ref=$1 label=$2 work=$3
here=${0:A:h}
repo=/Users/dphang/dev/agent-browser-wt/issue-184
copy="$work/$label copy/agent-browser"
fakehome="$work/$label home"
rm -rf "$work/$label copy" "$fakehome"
mkdir -p "$copy" "$fakehome/.claude/skills"
git -C $repo archive "$ref" | tar -x -C "$copy"
real_copy=$(realpath "$copy")
# a user-level install: ~/.claude/skills/browser -> <clone>/skills/browser (absolute link)
ln -s "$copy/skills/browser" "$fakehome/.claude/skills/browser"
skill="$copy/skills/browser/SKILL.md"

echo "# ref=$ref ($(git -C $repo rev-parse --short $ref)) copy=$copy"
echo
echo "## 1. grep -n '/Users/' SKILL.md"
grep -n '/Users/' "$skill"; rc=$?
[[ $rc == 1 ]] && echo "PASS 1 grep empty (exit $rc)" || echo "FAIL 1 grep not empty (exit $rc)"

echo
echo "## 2. documented setup line"
grep -n -A3 'The `abx` project lives' "$skill"

# root the documented text gives for a skill directory, per version
root_for() {  # $1 = skill directory as the harness reports it
  if grep -q 'realpath <this skill' "$skill"; then
    realpath "$1/../.."            # branch: realpath <this skill's directory>/../..
  else
    echo "$1/../.."                # main: "the directory two levels above this file"
  fi
}

run_row() {  # $1 = row name, $2 = project dir
  local out abxfile rc1 rc2
  out=$(cd / && uv run --project "$2" abx --help 2>&1); rc1=$?
  abxfile=$(cd / && uv run --project "$2" python -c 'import abx; print(abx.__file__)' 2>&1); rc2=$?
  echo "\$ cd / && uv run --project \"$2\" abx --help   -> exit $rc1"
  echo "$out" | head -2
  echo "\$ cd / && uv run --project \"$2\" python -c 'import abx; print(abx.__file__)'   -> exit $rc2: $abxfile"
  if [[ $rc1 == 0 && $rc2 == 0 && ${abxfile:A} == $real_copy/* ]]; then echo "PASS $1"; else echo "FAIL $1"; fi
  echo
}

echo
echo "## 3. root from each skill directory a harness may report, then uv run --project <root>/abx (from /)"
for d in "$copy/.claude/skills/browser" "$copy/skills/browser" "$fakehome/.claude/skills/browser"; do
  r=$(root_for "$d")
  echo "skill dir: $d"
  echo "root     : $r"
  run_row "3 root-from:${d#$work/}" "$r/abx"
done

if grep -q '/Users/dphang/dev/agent-browser/abx' "$skill"; then
  echo "## 3b. main's primary command, verbatim (absolute path)"
  run_row "3b main-absolute-path" /Users/dphang/dev/agent-browser/abx
fi

echo "## 4. from the repo root: uv run --project abx abx --help"
out=$(cd "$copy" && uv run --project abx abx --help 2>&1); rc=$?
echo "exit $rc"; [[ $rc == 0 ]] && echo "PASS 4" || echo "FAIL 4"

echo
echo "## 5. the line exactly as written, unquoted, on a path with a space"
r=$(realpath "$copy")
out=$(cd / && eval "uv run --project $r/abx abx --help" 2>&1); rc=$?
echo "\$ uv run --project $r/abx abx --help   -> exit $rc"; echo "$out" | head -2
[[ $rc == 0 ]] && echo "INFO 5 unquoted works" || echo "INFO 5 unquoted fails (needs quotes)"

echo
echo "## 6. act list vs parser (r1-coder/check_act_list.py)"
(cd / && uv run --project "$copy/abx" python "$here/../r1-coder/check_act_list.py" "$skill"); rc=$?
[[ $rc == 0 ]] && echo "PASS 6 act list (exit $rc)" || echo "FAIL 6 act list (exit $rc)"
echo "\$ grep -n 'parents=\[act\]' abx/abx/cli.py | wc -l"; grep -n 'parents=\[act\]' "$copy/abx/abx/cli.py" | wc -l
echo "\$ grep -n 'await self.act(' abx/abx/cli.py | wc -l"; grep -n 'await self.act(' "$copy/abx/abx/cli.py" | wc -l
