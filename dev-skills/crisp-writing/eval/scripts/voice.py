"""Sentence-voicing and edit-depth metrics per arm. Usage: python3 voice.py DIR  (reads DIR/passages.md, DIR/arms/*.md)
Approximate by design (regex, no parser). Code (fenced or inline) is ignored."""
import re, sys, os, json, difflib
D = sys.argv[1]
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1] for i in range(1, len(p), 2)}
def prose(s):
    s = "\n".join(l for l in s.splitlines() if not re.match(r"^(Context|Source):", l))
    s = re.sub(r"```.*?```", " ", s, flags=re.S); return re.sub(r"`[^`]*`", "CODE", s)
def sents(p):
    return [x.strip(" -*#\n") for x in re.split(r"(?<=[.!?:])\s+|\n\s*(?:[-*]|\d+\.)\s+|\n\n|\n#+ ", p) if re.search(r"[A-Za-z]{3}", x)]
IRREG = "done|made|given|taken|seen|shown|known|written|sent|run|built|kept|held|left|lost|put|set|read|found|brought|caught|thrown|driven|chosen|served"
PASSIVE = re.compile(r"\b(?:is|are|was|were|be|been|being|gets?|got)\s+(?:\w+ly\s+)?(?:\w+ed|" + IRREG + r")\b", re.I)
COPULA = re.compile(r"\b(?:is|are|was|were)\b", re.I)
NOMIN = re.compile(r"\b\w{3,}(?:tion|tions|ment|ments|ance|ence|ity|ness|ing of)\b", re.I)
YOU = re.compile(r"\byou(?:r|rs)?\b", re.I)
src = {k: prose(v) for k, v in secs(open(f"{D}/passages.md").read()).items()}
arms = {"original": src}
for f in sorted(os.listdir(f"{D}/arms")):
    if f.endswith(".md"): arms[f[:-3]] = {k: prose(v) for k, v in secs(open(f"{D}/arms/{f}").read()).items()}
out = {}
for a, ps in arms.items():
    W = P = C = N = Y = 0; same = tot = 0; dist = []
    for pid, t in ps.items():
        w = len(re.findall(r"[A-Za-z][A-Za-z'’-]*", t)); W += w
        P += len(PASSIVE.findall(t)); C += len(COPULA.findall(t)); N += len(NOMIN.findall(t)); Y += len(YOU.findall(t))
        s_src = {re.sub(r"\W+", " ", x).strip().lower() for x in sents(src[pid])}
        ss = sents(t); tot += len(ss); same += sum(re.sub(r"\W+", " ", x).strip().lower() in s_src for x in ss)
        dist.append(1 - difflib.SequenceMatcher(None, src[pid].split(), t.split()).ratio())
    out[a] = {"words": W, "passive_per100": round(100*P/W, 2), "is_are_per100": round(100*C/W, 2),
              "nominal_per100": round(100*N/W, 2), "you_per100": round(100*Y/W, 2),
              "sentences_kept_verbatim_pct": round(100*same/max(1, tot)), "word_edit_distance_pct": round(100*sum(dist)/len(dist))}
for a, v in out.items(): print(f"{a:14}", "  ".join(f"{k}={x}" for k, x in v.items()))
json.dump(out, open(f"{D}/voice.json", "w"), indent=1)
