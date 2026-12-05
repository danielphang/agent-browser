import struct, zlib, random, sys, types, ast
from pathlib import Path
src = Path("/Users/dphang/dev/agent-browser-wt/issue-73/stealth-check/t_abx.py").read_text()
mod = ast.parse(src); ns = {"struct": struct, "zlib": zlib, "Path": Path}
for n in mod.body:
    if isinstance(n, ast.FunctionDef) and n.name in ("png_size", "png_bbox"):
        exec(compile(ast.Module([n], []), "t", "exec"), ns)
def enc(w, h, px, bpp, ctype, filt):
    raw = bytearray(); prev = bytearray(w*bpp)
    for y in range(h):
        row = px[y]; f = filt(y); out = bytearray()
        for x in range(w*bpp):
            a = row[x-bpp] if x>=bpp else 0; up = prev[x]; c = prev[x-bpp] if x>=bpp else 0
            if f==0: p=0
            elif f==1: p=a
            elif f==2: p=up
            elif f==3: p=(a+up)//2
            else:
                pa,pb,pc=abs(up-c),abs(a-c),abs(a+up-2*c); p = a if pa<=pb and pa<=pc else up if pb<=pc else c
            out.append((row[x]-p)&255)
        raw += bytes([f]) + out; prev = row
    def chunk(t,d): return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,ctype,0,0,0))+chunk(b"IDAT",zlib.compress(bytes(raw))[:50])+chunk(b"IDAT",zlib.compress(bytes(raw))[50:])+chunk(b"IEND",b"")
rnd = random.Random(1)
for ctype,bpp in ((2,3),(6,4)):
    w,h=37,23
    px=[bytearray(sum(([rnd.randrange(256),rnd.randrange(150,256) if False else rnd.randrange(0,256),rnd.randrange(256)]+([255] if bpp==4 else []) for _ in range(w)),[])) for _ in range(h)]
    # wipe magenta-ish then paint a box
    for y in range(h):
        for x in range(w):
            px[y][x*bpp+1] = max(px[y][x*bpp+1], 100)
    for y in range(5,12):
        for x in range(9,30):
            px[y][x*bpp:x*bpp+3]=bytes([255,0,255])
    p=Path(f"t{ctype}.png"); p.write_bytes(enc(w,h,px,bpp,ctype,lambda y:y%5))
    print(ctype, ns["png_size"](p), ns["png_bbox"](p, lambda r,g,b: r>200 and g<60 and b>200))
