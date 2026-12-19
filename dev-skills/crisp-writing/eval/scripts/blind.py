"""Build a blinded judge packet. Usage: python3 blind.py ROUND_DIR KEY_DIR SEED
Versions: the untouched original plus every ROUND_DIR/arms/*.md. Each passage gets its own shuffle, seeded by SEED
and the passage id, so a rerun with the same seed gives the same labels. The key goes to KEY_DIR only: keep that
folder out of the judges' reach. The packet goes to ROUND_DIR/judge/packet.md."""
import re, json, random, sys, os
B, K, SEED = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(f"{B}/judge", exist_ok=True); os.makedirs(K, exist_ok=True)
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1].strip() for i in range(1, len(p), 2)}
src = secs(open(f"{B}/passages.md").read())
def strip_meta(s): return "\n".join(l for l in s.splitlines() if not re.match(r"^(Context|Source):", l)).strip()
arms = {"original": {k: strip_meta(v) for k, v in src.items()}}
for f in sorted(os.listdir(f"{B}/arms")):
    if f.endswith(".md"):
        s = secs(open(f"{B}/arms/{f}").read()); assert set(s) == set(src), (f, s.keys()); arms[f[:-3]] = s
names = sorted(arms); labels = "ABCDEFGHIJKL"[:len(names)]
key, out = {}, ["# Judge packet\n\nFor each passage: the SOURCE (with its context), then candidate rewrites labelled A–%s in random order. One candidate may be identical to the source; score it like any other.\n" % labels[-1]]
for pid in sorted(src, key=lambda x: int(x[1:])):
    order = names[:]; random.Random(f"{SEED}-{pid}").shuffle(order)
    key[pid] = dict(zip(labels, order))
    ctx = [l for l in src[pid].splitlines() if l.startswith("Context:")][0]
    out.append(f"\n---\n\n# {pid}\n{ctx}\n\n## SOURCE\n\n{strip_meta(src[pid])}\n")
    for lab, n in zip(labels, order): out.append(f"\n## {pid} candidate {lab}\n\n{arms[n][pid]}\n")
open(f"{B}/judge/packet.md", "w").write("\n".join(out)); json.dump(key, open(f"{K}/key.json", "w"), indent=1)
print("arms:", names, "packet words:", len(" ".join(out).split()))
