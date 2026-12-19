"""Count scaffolding lead-ins: sentences that announce what follows. Usage: python3 leadins.py [--list] FILE.md [...]
Each file has sections headed '## P1' .. '## Pn'. Fenced code is skipped; inline code becomes CODE. Headings and table
rows are not candidates.
Two counts per section:
- colon_leadins: every prose sentence that ends its line with a colon and is followed by a list, a table, a code
  block, a quote or a new paragraph. This is the candidate set. It includes plain labels ("Reproduction:") and
  honest list introductions ("To reproduce, run:").
- scaffold: the candidates that count the items that follow ("Three things matter:", "which broke both callers:"),
  point forward at them ("Here's what changed:", "The following checks ran:", "It passes if all of these hold:")
  or say only that they exist ("The measures are:"), plus announcing sentences with no colon ("Here's where
  things stand.", "Below is a summary of the runs."). The patterns are ANNOUNCE and NOCOLON below.
Version 2. Version 1 (leadins_v1.py) matched a count only before a noun from a fixed list. A hand check of all 93
distinct candidates in the first 42 runs' drafts (159 occurrences), read with no arm names, found it right on 15 of
15 hits and blind to 17 of 32 lead-in occurrences ("with two effects:", "these settings:", "The measures are:").
Version 2 matches any number word and any "these", and agrees with the hand labels on all 93. On the round-4
drafts both versions find the same 7 of 34."""
import re, sys, json
COUNT = r"\b(?:two|three|four|five|six|seven|eight|nine|ten|both|several|a few|a couple of)\b"
POINT = r"\bhere(?:'s| is| are)\b|\bthe following\b|\bas follows\b|\b(?:shown|listed|given|described|summari[sz]ed) below\b|\bbelow (?:is|are)\b|\b(?:these|those)\b"
EMPTY = r"^(?:they|these|those|the \w+(?: \w+)?) (?:are|is):$"
ANNOUNCE = re.compile(COUNT + "|" + POINT + "|" + EMPTY, re.I)
NOCOLON = re.compile(r"^(?:here(?:'s| is| are)\b|below (?:is|are)\b|the following\b|this (?:section|report|document) (?:covers|describes|explains|summari[sz]es|shows|lists|documents)\b|"
                     r"(?:a |the )?(?:quick |short |brief )(?:summary|overview|rundown|recap|status|update)\b)", re.I)
def sections(text):
    parts = re.split(r"^## (P\d+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i+1] for i in range(1, len(parts), 2)} if len(parts) > 1 else {"all": text}
def prose_lines(s):
    out, fence = [], False
    for l in s.splitlines():
        if l.strip().startswith("```"): fence = not fence; out.append("<<BLOCK>>" if fence else ""); continue
        if fence or re.match(r"^(Context|Source):", l): continue
        out.append(re.sub(r"`[^`]*`", "CODE", l))
    return out
def clean(l): return re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+|^\s*>\s?", "", l).replace("**", "").replace("__", "").strip()
def is_struct(l): return bool(re.match(r"^\s*(?:[-*+]|\d+[.)])\s+|^\s*\||^\s*>|^<<BLOCK>>", l))
def scan(s):
    ls = prose_lines(s); colon, scaf = [], []
    for i, l in enumerate(ls):
        if not l.strip() or l.lstrip().startswith("#") or l.lstrip().startswith("|") or l.startswith("<<BLOCK>>"): continue
        c = clean(l)
        sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", c) if x.strip()]
        if not sents: continue
        last = sents[-1]
        if last.endswith(":"):
            nxt = next((x for x in ls[i+1:] if x.strip()), "")
            if is_struct(nxt) or (i + 1 < len(ls) and not ls[i+1].strip()):   # followed by a list, table, code or a new paragraph
                colon.append(last)
                if ANNOUNCE.search(last): scaf.append(last)
            body = sents[:-1]
        else: body = sents
        for x in body:
            if NOCOLON.search(x): scaf.append(x)
    return {"colon_leadins": colon, "scaffold": scaf}
if __name__ == "__main__":
    ls = "--list" in sys.argv; files = [a for a in sys.argv[1:] if a != "--list"]; out = {}
    for f in files: out[f.split("/")[-1]] = {k: scan(v) for k, v in sections(open(f).read()).items()}
    if ls:
        for f, s in out.items():
            for k, r in s.items():
                for x in r["colon_leadins"]: print(("S " if x in r["scaffold"] else ". ") + f"{f} {k}: {x}")
                for x in r["scaffold"]:
                    if x not in r["colon_leadins"]: print(f"S {f} {k}: {x}   [no colon]")
    else: print(json.dumps({f: {k: {c: len(v) for c, v in r.items()} for k, r in s.items()} for f, s in out.items()}, indent=1))
