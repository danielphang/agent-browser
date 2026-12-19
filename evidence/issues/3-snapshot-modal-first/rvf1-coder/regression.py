"""rvf1 coder (copy of r5-verifier/regression.py): summarise e2e-branch.txt vs e2e-main.txt (same local pages, same commands, throwaway Chromes).
Per page/cap: is the open modal's Close button listed, on which line, is the note there, and how many page buttons."""
import re, sys
from pathlib import Path
here = Path(__file__).parent
def blocks(path):
    out, cur = {}, None
    for ln in path.read_text().splitlines():
        m = re.match(r"########## \S+ (\S+) max=(\S+)", ln)
        if m: cur = m.groups(); out[cur] = []; continue
        if cur: out[cur].append(ln)
    return out
def summary(lines):
    snap = lines[lines.index(next(l for l in lines if " abx snapshot" in l)):]
    body = [l for l in snap if l.startswith(("http", "-", " ", "…", "---"))]
    close = next((i for i, l in enumerate(body) if 'button "Close modal"' in l or 'button "Close drawer"' in l), None)
    note = next((i for i, l in enumerate(body) if "rest of the page is behind" in l), None)
    books = sum(('button "Book row' in l or 'button "Page button' in l) for l in body)
    return f"close_line={close} note_line={note} page_buttons={books} lines={len(body)}"
b, m = blocks(here / "e2e-branch.txt"), blocks(here / "e2e-main.txt")
for k in b:
    print(f"{k[0]:18} max={k[1]:7} branch: {summary(b[k]):55} main: {summary(m[k])}")
