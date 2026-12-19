import re, sys
# Split e2e.txt per (page, max) section; take the snapshot output (after "abx snapshot" command line up to [exit]).
txt = open(sys.argv[1]).read()
for sec in re.split(r"^########## ", txt, flags=re.M)[1:]:
    head, body = sec.split("\n", 1)
    snap = body.split("abx snapshot", 1)[1].split("\n", 1)[1].rsplit("[exit", 1)[0].rstrip("\n")
    ls = snap.split("\n")
    note = next((i for i, l in enumerate(ls) if "dialog open: the rest of the page is behind it" in l), None)
    # ls[0] is abx's "ok", ls[1] the url line; the moved block is ls[2:note] minus its own truncation line
    blk = [l for l in ls[2:note] if not l.startswith("… truncated")] if note is not None else []
    block = "\n".join(blk)
    print(f"{head}: chars={len(snap)} page_buttons={sum('Book row' in l for l in ls)} category_links={sum('Category' in l for l in ls)}"
          f" note={'line %d' % (note + 1) if note is not None else 'none'} moved_block_chars={len(block)} first_after_url={ls[2][:50]!r} block_truncated={any(l.startswith("… truncated") for l in ls[2:note or 0])}")
