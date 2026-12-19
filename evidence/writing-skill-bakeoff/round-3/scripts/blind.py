"""Build blinded judge packet. Arms: original + arms/*.md. Per-passage shuffle; key written to KEY dir only."""
import re, json, random, sys, os
B, K = sys.argv[1], sys.argv[2]
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1].strip() for i in range(1, len(p), 2)}
src = secs(open(f"{B}/passages.md").read())
def strip_meta(s): return "\n".join(l for l in s.splitlines() if not re.match(r"^(Context|Source):", l)).strip()
arms = {"original": {k: strip_meta(v) for k, v in src.items()}}
for f in sorted(os.listdir(f"{B}/arms")):
    if f.endswith(".md"):
        s = secs(open(f"{B}/arms/{f}").read()); assert set(s) == set(src), (f, s.keys()); arms[f[:-3]] = s
names = sorted(arms); labels = "ABCDEFGHIJ"[:len(names)]
key, out = {}, ["# Judge packet\n\nFor each passage: the SOURCE (with its context), then candidate rewrites labelled A–%s in random order. One candidate may be identical to the source; score it like any other.\n" % labels[-1]]
for pid in sorted(src, key=lambda x: int(x[1:])):
    order = names[:]; random.Random(f"abx-bakeoff-r3b-{pid}").shuffle(order)
    key[pid] = dict(zip(labels, order))
    ctx = [l for l in src[pid].splitlines() if l.startswith("Context:")][0]
    out.append(f"\n---\n\n# {pid}\n{ctx}\n\n## SOURCE\n\n{strip_meta(src[pid])}\n")
    for lab, n in zip(labels, order): out.append(f"\n## {pid} candidate {lab}\n\n{arms[n][pid]}\n")
open(f"{B}/judge/packet.md", "w").write("\n".join(out)); json.dump(key, open(f"{K}/key.json", "w"), indent=1)
print("arms:", names, "packet words:", len(" ".join(out).split()))
