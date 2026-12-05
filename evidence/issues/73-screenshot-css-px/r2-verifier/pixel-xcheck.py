# r2-verifier: independent check (Pillow, not t_abx.py) that the point t_abx.py now clicks, (380,210),
# is on the magenta button in the screenshot abx wrote, and where the magenta pixels are.
import sys
from PIL import Image
for p in sys.argv[1:]:
    im = Image.open(p).convert("RGB")
    w, h = im.size
    px = im.load()
    pts = [(x, y) for y in range(h) for x in range(w) if (lambda r, g, b: r - g > 120 and b - g > 120)(*px[x, y])]
    box = (min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)) if pts else None
    c = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2) if box else None
    print(f"{p}: size={im.size} magenta_bbox={box} bbox_centre={c} pixel(380,210)={px[380, 210] if w > 380 else None}")
