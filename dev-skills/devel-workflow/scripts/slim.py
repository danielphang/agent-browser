#!/usr/bin/env python3
"""Move an issue's bulky raw evidence out of git, leaving what a reader of the PR needs.

Usage: slim.py <evidence/issues/N-slug> [...]     move and cut; print one line per folder
       slim.py --check <evidence/issues/N-slug>   exit 1 when the folder is not slim, not committed, or a raw file
                                                  it lists is missing or changed

Run it on the issue's evidence folder before every commit. It
- moves every file in a subfolder of a round folder (run dirs, repro dirs, mutants), and every other file over
  100 KB, to the raw folder;
- cuts a .txt, .log or .out file over 60 lines to an excerpt in place, after copying the full file to the raw
  folder. The excerpt keeps the first 5 and last 15 lines and every line the gates read: `INFO frontmost`, FAIL,
  NOT-EXERCISED, the focus checks, `SUMMARY` and pytest's counts;
- lists each file it moved or cut in the issue folder's MANIFEST.tsv: path, bytes, sha256, `moved` or `excerpt`.
Every .md file, verdict.json, gates.txt and flakes.txt stays as it is at any depth, and so does every other small
file in a round folder. gate.py accepts a moved file as evidence while its MANIFEST.tsv row exists and the raw folder
holds a file with the row's size and sha256.

The raw folder is $ABX_EVIDENCE_RAW, or `<main checkout>-evidence` beside the main checkout, which is the same folder
from every worktree. A file keeps its path below `evidence/`. This script deletes nothing there: when another file
already has the path (two worktrees of one issue, a log written again), the older one is renamed to
`<name>.<first 12 characters of its sha256>` and stays. Standard library only.
"""
import functools
import hashlib
import os
import posixpath
import re
import shutil
import subprocess
import sys
from pathlib import Path

MANIFEST = "MANIFEST.tsv"
KEPT = {"verdict.json", "gates.txt", "flakes.txt", MANIFEST}  # never moved or cut, like every .md file
TEXT = {".txt", ".log", ".out"}
MAX_LINES = 60
MAX_BYTES = 100_000
HEAD, TAIL, MAX_FAILS = 5, 15, 200
MARK = "[excerpt: "
# Lines unlocked_run_debt.py, report.py --check and a reader of a run need, however many there are.
ALWAYS = re.compile(r"^INFO frontmost before launch|^NOT-EXERCISED |NOT EXERCISED|^SUMMARY\b"
                    r"|^(PASS|FAIL) .*(focus|frontmost)|\b\d+ (passed|failed|errors?)\b")
FAILS = re.compile(r"^(FAIL|FAILED|ERROR) ")


@functools.lru_cache(maxsize=None)
def raw_root(start):
    """The raw folder for the checkout that holds `start`, or None when there is no git checkout and no override."""
    if os.environ.get("ABX_EVIDENCE_RAW"):
        return Path(os.environ["ABX_EVIDENCE_RAW"]).expanduser()
    out = subprocess.run(["git", "-C", str(start), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                         capture_output=True, text=True)
    if out.returncode:
        return None
    main = Path(out.stdout.strip()).parent
    return main.with_name(main.name + "-evidence")


def below_evidence(path):
    """`path` relative to the nearest folder named `evidence` above it."""
    parts = path.resolve().parts
    return Path(*parts[len(parts) - parts[::-1].index("evidence"):])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(issue):
    """{path: (bytes, sha256, kind)} from the issue folder's MANIFEST.tsv; empty when it has none."""
    try:
        text = (issue / MANIFEST).read_text()
    except OSError:
        return {}
    rows = (line.split("\t") for line in text.splitlines() if line and not line.startswith("#"))
    return {path: (int(size), sha, kind) for path, size, sha, kind in rows}


def write_atomic(path, text):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def write_manifest(issue, rows):
    write_atomic(issue / MANIFEST,
                 "# files slim.py moved to the raw evidence folder or cut to an excerpt: path, bytes, sha256, kind\n"
                 + "".join(f"{rel}\t{size}\t{sha}\t{kind}\n" for rel, (size, sha, kind) in sorted(rows.items())))


def raw_file(round_folder, evidence):
    """(raw path, bytes, sha256) for an evidence file slim.py took out of `round_folder`, or None when MANIFEST.tsv
    has no row for it. The raw path is None when the raw folder cannot be found."""
    issue = round_folder.parent
    rel = posixpath.normpath(f"{round_folder.name}/{evidence}")  # a verdict may cite another round: ../r2-verifier/x
    row = read_manifest(issue).get(rel)
    if not row:
        return None
    root = raw_root(str(issue))
    return (root / below_evidence(issue) / rel if root else None), row[0], row[1]


def find_raw(raw, size, sha):
    """The raw copy with this size and sha256: `raw` itself, or `raw.<12 of sha>` once a later file took the name."""
    for path in (raw, raw.with_name(f"{raw.name}.{sha[:12]}")):
        if sha == "symlink":
            if path.is_symlink():
                return path
        elif path.is_file() and path.stat().st_size == size and digest(path) == sha:
            return path
    return None


def is_excerpt(path):
    with path.open(errors="replace") as f:
        return f.read(len(MARK)) == MARK


def plan(issue):
    """[(file, 'moved' | 'excerpt')] for each file under the issue folder that slim.py would still change."""
    todo = []
    for path in sorted(p for p in issue.rglob("*") if p.is_symlink() or p.is_file()):
        if path.suffix == ".md" or path.name in KEPT:
            continue
        if len(path.relative_to(issue).parts) >= 3:
            todo.append((path, "moved"))
        elif path.is_symlink():
            continue
        elif path.suffix in TEXT and not is_excerpt(path) and len(path.read_bytes().splitlines()) > MAX_LINES:
            todo.append((path, "excerpt"))
        elif path.stat().st_size > MAX_BYTES and not (path.suffix in TEXT and is_excerpt(path)):
            todo.append((path, "moved"))
    return todo


def excerpt(lines, where, sha):
    """The lines of a long text file that stay in git, under a first line that says where the full file is."""
    keep = set(range(HEAD)) | set(range(len(lines) - TAIL, len(lines)))
    fails = 0
    for i, line in enumerate(lines):
        if ALWAYS.search(line):
            keep.add(i)
        elif FAILS.match(line) and fails < MAX_FAILS:
            keep.add(i)
            fails += 1
    out, last = [f"{MARK}{len(keep)} of {len(lines)} lines; full file: {where} in the raw evidence folder, or "
                 f"that name plus .{sha[:12]} (see slim.py); sha256 {sha}]"], -1
    for i in sorted(keep):
        if i > last + 1:
            out.append(f"[… {i - last - 1} lines cut …]")
        out.append(lines[i])
        last = i
    return "\n".join(out) + "\n"


def store(path, dest, sha, copy):
    """Put `path` at `dest` in the raw folder, moving it unless `copy`. A different file already at `dest` keeps
    its content under `<name>.<12 of its sha256>`."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink():
        dest.unlink()
    elif dest.is_file():
        old = digest(dest)
        if old == sha:
            if not copy:
                path.unlink()
            return
        os.replace(dest, dest.with_name(f"{dest.name}.{old[:12]}"))
    if copy:
        tmp = dest.with_name(dest.name + ".tmp")
        shutil.copy2(path, tmp)
        os.replace(tmp, dest)
    else:
        shutil.move(str(path), str(dest))


def slim(issue):
    """Apply plan(issue). -> (files moved, files cut, bytes that left the folder, the raw folder used).
    Each file's MANIFEST.tsv row is written before the file is touched, so a run that stops halfway can be run again."""
    todo = plan(issue)
    root = raw_root(str(issue))
    if todo and root is None:
        raise SystemExit(f"slim.py: {issue} is in no git checkout; set ABX_EVIDENCE_RAW to the raw folder")
    rows = read_manifest(issue)
    freed = 0
    for path, kind in todo:
        rel = path.relative_to(issue).as_posix()
        data = None if path.is_symlink() else path.read_bytes()
        size, sha = (0, "symlink") if data is None else (len(data), hashlib.sha256(data).hexdigest())
        rows[rel] = (size, sha, kind)
        write_manifest(issue, rows)
        store(path, root / below_evidence(issue) / rel, sha, copy=kind == "excerpt")
        if kind == "excerpt":
            write_atomic(path, excerpt(data.decode(errors="replace").splitlines(),
                                       (below_evidence(issue) / rel).as_posix(), sha))
        freed += size - (path.stat().st_size if kind == "excerpt" else 0)
    for folder in sorted((p for p in issue.rglob("*") if p.is_dir() and not p.is_symlink()), reverse=True):
        if not any(folder.iterdir()):
            folder.rmdir()
    live = {rel: row for rel, row in rows.items()
            if not ((issue / rel).is_file() and (row[2] == "moved" or not is_excerpt(issue / rel)))}
    if live != read_manifest(issue):
        write_manifest(issue, live)
    return sum(k == "moved" for _, k in todo), sum(k == "excerpt" for _, k in todo), freed, root


def unsound(issue):
    """What --check reports besides plan(): files in the folder that are not committed, and MANIFEST.tsv rows whose
    raw file is missing or changed."""
    lines = []
    status = subprocess.run(["git", "-C", str(issue), "status", "--porcelain", "--", "."], capture_output=True, text=True)
    if status.returncode == 0:
        lines += [f"not committed: {row}" for row in status.stdout.splitlines()]
    root = raw_root(str(issue))
    for rel, (size, sha, _) in sorted(read_manifest(issue).items()):
        if root is None or not find_raw(root / below_evidence(issue) / rel, size, sha):
            lines.append(f"raw file missing or changed: {rel}")
    return lines


def is_issue_folder(folder):
    full = folder.resolve()
    return folder.is_dir() and full.parent.name == "issues" and full.parent.parent.name == "evidence"


def main(argv):
    check = "--check" in argv[1:]
    folders = [Path(a) for a in argv[1:] if a != "--check"]
    if not folders or not all(is_issue_folder(f) for f in folders):
        print(__doc__ + "\nEach argument must be one issue folder: evidence/issues/<N>-<slug>.", file=sys.stderr)
        return 2
    if check:
        problems = [f"{f.name}: not slim: {path.relative_to(f)} ({'move' if kind == 'moved' else 'cut'})"
                    for f in folders for path, kind in plan(f)]
        if problems:
            problems.append(f"run: python3 {Path(__file__).name} " + " ".join(str(f) for f in folders))
        problems += [f"{f.name}: {line}" for f in folders for line in unsound(f)]
        print("\n".join(problems), end="\n" if problems else "")
        return 1 if problems else 0
    for folder in folders:
        moved, cut, freed, root = slim(folder)
        print(f"{folder.name}: moved {moved} files, cut {cut} to excerpts, {freed / 1e6:.1f} MB out of git"
              + (f"; full files under {root / below_evidence(folder)}" if moved or cut else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
