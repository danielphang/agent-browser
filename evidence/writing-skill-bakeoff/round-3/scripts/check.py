"""Flag Claudeism candidates in Markdown prose. Usage: python3 check.py FILE.md [...]  (--json for counts per '## Pn' section)
Candidates, not verdicts: a real contrast or a needed ID can stay. Code (fenced or `inline`) and URLs are ignored."""
import re, sys, json
CLEFT = re.compile(r"\b(?:is|are|was|were|be|being)\s+the\s+(?:part|thing|one|piece|bit|step|layer|reason)s?\s+(?:that|which|why)\b|\bwhat (?:really )?(?:matters|makes \w+ work|counts)\b", re.I)
NOTX = re.compile(r"\bnot (?:just|only|merely|simply)\b|,\s+not\s+(?!yet\b|run\b|reproduced\b|exercised\b)[a-z`\"]|\brather than\b|\binstead of\b|\bisn'?t\b[^.;]{0,40}, it'?s\b|\bless \w+, more\b", re.I)
ID = r"(?:#\d+|\b[A-Z]{1,4}\d*(?:-[A-Za-z]*\d+)+\b|\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b|\b(?:rv?f?|rvf|RR|RV)\d+\b)"
DESCR = r"(?:issue|issues|PR|pull request|commit|head|finding|findings|nit|nits|note|round|run|check|flake|ticket|follow-up|job|step|lane|merge|fix|test|tests|in)"
def prose(s):
    s = re.sub(r"```.*?```", " ", s, flags=re.S); s = re.sub(r"`[^`]*`", "CODE", s); return re.sub(r"https?://\S+", "URL", s)
def bare_ids(p):
    hits = []
    for m in re.finditer(ID, p):
        pre = p[:m.start()]
        if pre.count("(") > pre.count(")"): continue          # inside parentheses: secondary
        if re.search(DESCR + r"\s+$", pre, re.I): continue      # "issue #12", "commit 4f2c9e1": described
        hits.append(m.group(0))
    return hits
def scan(text):
    p = prose(text)
    return {"cleft": CLEFT.findall(p), "not_x_but_y": NOTX.findall(p), "bare_id": bare_ids(p)}
if __name__ == "__main__":
    js = "--json" in sys.argv; files = [a for a in sys.argv[1:] if a != "--json"]; out = {}
    for f in files:
        t = open(f).read(); parts = re.split(r"^## (P\d+)\s*$", t, flags=re.M)
        secs = {parts[i]: parts[i+1] for i in range(1, len(parts), 2)} if len(parts) > 1 else {"all": t}
        secs = {k: "\n".join(l for l in v.splitlines() if not re.match(r"^(Context|Source):", l)) for k, v in secs.items()}
        out[f.split("/")[-1]] = {k: scan(v) for k, v in secs.items()}
    if js: print(json.dumps({f: {k: {c: len(v) for c, v in r.items()} for k, r in s.items()} for f, s in out.items()}, indent=1))
    else:
        for f, s in out.items():
            for k, r in s.items():
                for c, v in r.items():
                    if v: print(f"{f} {k} {c}: {v}")
