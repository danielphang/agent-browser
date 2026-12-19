"""Verifier r1 (#364): the committed doc.pdf equals make_pdf.pdf(PAGES, TITLE), and the PDF's structure is sound.
Run: python3 -I fixture_check.py <worktree root>. Writes nothing into the worktree."""
import hashlib, re, sys
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, str(root / "stealth-check"))
import make_pdf
built = make_pdf.pdf(make_pdf.PAGES, make_pdf.TITLE)
committed = (root / "stealth-check/www/doc.pdf").read_bytes()
print("built sha1    ", hashlib.sha1(built).hexdigest(), len(built))
print("committed sha1", hashlib.sha1(committed).hexdigest(), len(committed))
print("equal:", built == committed)
# xref offsets point at "<n> 0 obj"
m = re.search(rb"xref\n0 (\d+)\n0000000000 65535 f \n((?:\d{10} 00000 n \n)+)", committed)
offs = [int(x) for x in re.findall(rb"(\d{10}) 00000 n", m.group(2))]
ok = all(committed[o:].startswith(f"{i} 0 obj".encode()) for i, o in enumerate(offs, 1))
print("xref entries:", len(offs), "all point at their object:", ok)
sx = int(re.search(rb"startxref\n(\d+)", committed).group(1))
print("startxref points at 'xref':", committed[sx:sx+4] == b"xref")
for n, s in re.findall(rb"/Length (\d+) >>\nstream\n(.*?)\nendstream", committed, re.S):
    print("stream /Length", int(n), "actual", len(s), "match", int(n) == len(s), s.decode())
