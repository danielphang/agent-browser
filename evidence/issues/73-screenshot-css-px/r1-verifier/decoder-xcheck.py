# Cross-check t_abx.png_bbox/png_size against Pillow on the verifier's screenshots.
import sys, ast, struct, zlib
from pathlib import Path
from PIL import Image
src = Path(sys.argv[1]).read_text()
mod = ast.parse(src)
ns = {"struct": struct, "zlib": zlib, "Path": Path}
for n in mod.body:
    if isinstance(n, ast.FunctionDef) and n.name in ("png_size", "png_bbox"):
        exec(compile(ast.Module([n], []), "t_abx.py", "exec"), ns)
match = lambda r, g, b: r - g > 120 and b - g > 120
for p in sys.argv[2:]:
    im = Image.open(p).convert("RGB"); w, h = im.size; px = im.load()
    pts = [(x, y) for y in range(h) for x in range(w) if match(*px[x, y])]
    pil = (min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)) if pts else None
    ours = ns["png_bbox"](p, match)
    print(p.split("/")[-1], "size t_abx=", ns["png_size"](p), "pillow=", (w, h), "| bbox t_abx=", ours, "pillow=", pil, "| agree=", ours == pil and ns["png_size"](p) == (w, h))
