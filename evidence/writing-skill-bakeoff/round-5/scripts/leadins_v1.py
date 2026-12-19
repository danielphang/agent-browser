"""Version 1, kept for the record: round 5 counted with leadins.py (version 2) after the hand check found this
pattern's closed noun list missed half the lead-ins. Count scaffolding lead-ins: sentences that announce what follows. Usage: python3 leadins.py [--list] FILE.md [...]
Each file has sections headed '## P1' .. '## Pn'. Fenced code is skipped; inline code becomes CODE. Headings and table
rows are not candidates.
Two counts per section:
- colon_leadins: every prose sentence that ends its line with a colon and is followed by a list, a table, a code
  block, a quote or a new paragraph. This is the candidate set. It includes plain labels ("Reproduction:") and
  honest list introductions ("To reproduce, run:").
- scaffold: the candidates that count the items that follow or point forward at them ("Here's what changed:",
  "Three things matter:", "The following checks ran:", "The trial passes if all of these hold:"), plus announcing
  sentences with no colon ("Here's where things stand.", "Below is a summary of the runs."). The patterns are
  ANNOUNCE and NOCOLON below. They were written on the round-4 drafts and fixed before the round-5 drafts were
  counted. The round-5 section of REPORT.md gives the hand-checked precision and recall."""
import re, sys, json
NUM = r"(?:two|three|four|five|six|seven|eight|nine|ten|\d+|several|a few|a couple of|both|these|those)"
NOUN = (r"(?:things?|changes?|fix(?:es)?|items?|points?|steps?|reasons?|parts?|pieces?|checks?|issues?|bugs?|cases?|ways?|notes?|"
        r"measures?|runs?|files?|tests?|commits?|prs?|nits?|results?|facts?|problems?|areas?|sections?|questions?|conditions?|"
        r"criteria|caveats?|gaps?|options?|callers?|follow-ups?|findings?|observations?|details?|signals?|numbers?)")
ANNOUNCE = re.compile(
    r"\bhere(?:'s| is| are)\b|\bthe following\b|\bas follows\b|\b(?:shown|listed|described|summari[sz]ed|given|detailed) below\b|"
    r"\bbelow (?:is|are|shows?|lists?)\b|\b(?:the|this) (?:table|list|section|summary) (?:below )?(?:shows?|lists?|gives?|covers?|summari[sz]es?|compares?|describes?)\b|"
    r"\b" + NUM + r"\s+(?:\w+\s+){0,2}?" + NOUN + r"\b[^.]{0,40}$|"
    r"\b(?:all|each|any|both|one|none|every one)(?:\s+\w+)?\s+of\s+(?:these|those|them)\b|\b(?:these|those)\s*:$|"
    r"\b(?:what|where|how)\s+(?:(?:has|have|is|was|it|this|that|things?|we|i|you|each|the \w+)\s+)?(?:changed|happened|stands?|works?|merged|remains?|went|landed|left|open|next|matters?|to (?:do|know|expect))\b|"
    r"\b(?:a |the |quick |short |brief )+(?:summary|overview|breakdown|rundown|recap|status|update)\b|"
    r"\bin (?:short|brief|summary|detail)\b|\bat a glance\b|\b(?:tl;?dr|bottom line|the short version|the upshot|the details|details)\b|"
    r"\bthis (?:pr|change|section|report|issue|reply|document|branch) (?:does|covers|describes|explains|summari[sz]es|shows|lists|documents|makes|contains|has)\b[^.]{0,60}$",
    re.I)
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
