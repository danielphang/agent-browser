"""Build a bake-off report page from a scored round.

Usage:
  python3 build_report.py ROUND_DIR REPORT_SRC OUT.html

ROUND_DIR holds passages.md, arms/*.md and judge/ (key.json, judge-opus.json, judge-fable.json).
REPORT_SRC holds the hand-written parts of the page:
  style.html    page-specific CSS
  body.html     the narrative, with a {{CMP}} marker where the before-and-after comparisons go
  compare.json  {"title", "left", "right", "other_run", "left_label", "right_label", "passages": [
                 {"id", "title", "why"}, ...]}
The shared header and theme come from ../report/head.html next to this script.
The comparison blocks are generated: both versions' text, both judges' notes, the mean score and the
check.py count for each passage, and the original in a collapsible block.
"""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))  # dev-skills/crisp-writing, for check.py
import check  # noqa: E402

W = dict(D1=15, D2=15, D3=15, D4=15, D5=10, D6=10, D7=20)


def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M)
    return {p[i]: p[i + 1].strip() for i in range(1, len(p), 2)}


def strip_meta(s):
    return "\n".join(l for l in s.splitlines() if not re.match(r"^(Context|Source):", l)).strip()


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)


def md(t):
    """Small Markdown subset: headings, bullets, numbered items, code fences, paragraphs."""
    out, para, lst, code = [], [], None, None

    def flush():
        nonlocal para
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []

    def endlist():
        nonlocal lst
        if lst:
            out.append(f"</{lst}>")
            lst = None

    for line in t.splitlines():
        l = line.rstrip()
        if l.startswith("```"):
            if code is None:
                flush(); endlist(); code = []
            else:
                out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>"); code = None
            continue
        if code is not None:
            code.append(line); continue
        if not l.strip():
            flush(); continue
        m = re.match(r"^#{1,3}\s+(.*)", l)
        if m:
            flush(); endlist(); out.append(f'<p class="h">{inline(m.group(1))}</p>'); continue
        m = re.match(r"^\s*[-*]\s+(.*)", l); n = re.match(r"^\s*(\d+)\.\s+(.*)", l)
        if m or n:
            flush(); kind = "ul" if m else "ol"
            if lst != kind:
                endlist(); out.append(f"<{kind}>"); lst = kind
            out.append("<li>" + inline((m or n).group(1 if m else 2))); continue
        if lst and line.startswith(("   ", "  ")):
            out[-1] += " " + inline(l.strip()); continue
        endlist(); para.append(l.strip())
    flush(); endlist()
    return "\n".join(x if not x.startswith("<li>") else x + "</li>" for x in out)


def main(B, SRC, OUT):
    src = {k: strip_meta(v) for k, v in secs(open(f"{B}/passages.md").read()).items()}
    cfg = json.load(open(f"{SRC}/compare.json"))
    arm = lambda name: secs(open(f"{B}/arms/{name}.md").read())
    left, right = arm(cfg["left"]), arm(cfg["right"])
    key = json.load(open(f"{B}/judge/key.json"))
    inv = {p: {v: k for k, v in m.items()} for p, m in key.items()}
    J = {j: json.load(open(f"{B}/judge/judge-{j}.json")) for j in ["opus", "fable"]}

    def sc(j, p, a):
        s = J[j]["passages"][p][inv[p][a]]
        ok = s["gate"].lower().startswith("pass")
        return (sum(s[d] * w for d, w in W.items()) / 5 if ok else 0), s["note"]

    mean = lambda p, a: sum(sc(j, p, a)[0] for j in J) / 2
    hits = lambda t: sum(len(v) for v in check.scan(t).values())

    blocks = []
    for i, ps in enumerate(cfg["passages"], 1):
        p = ps["id"]
        ln, rn = [sc(j, p, cfg["left"]) for j in J], [sc(j, p, cfg["right"]) for j in J]
        lm, rm = mean(p, cfg["left"]), mean(p, cfg["right"])
        om, xm = mean(p, "original"), mean(p, cfg["other_run"])
        wl, wr = ("win" if lm > rm else ""), ("win" if rm > lm else "")
        blocks.append(f'''<article class="cmp">
  <header><span class="id">Comparison {i} of {len(cfg["passages"])}</span><h3>{html.escape(ps["title"])}</h3>
  <div class="scores"><span>original <b>{om:.1f}</b> · {hits(src[p])} flagged</span><span class="{wl}">{cfg["left_short"]} <b>{lm:.1f}</b> · {hits(left[p])} flagged</span><span class="{wr}">{cfg["right_short"]} <b>{rm:.1f}</b> · {hits(right[p])} flagged</span><span>{cfg["right_short"]}, other run <b>{xm:.1f}</b></span></div>
  <p class="why">{html.escape(ps["why"])}</p></header>
  <div class="pair">
    <div class="col ctl"><div class="lab">{cfg["left_label"]}</div>{md(left[p])}
      <div class="notes"><p><b>Opus judge:</b> {html.escape(ln[0][1])}</p><p><b>Fable judge:</b> {html.escape(ln[1][1])}</p></div></div>
    <div class="col hum"><div class="lab">{cfg["right_label"]}</div>{md(right[p])}
      <div class="notes"><p><b>Opus judge:</b> {html.escape(rn[0][1])}</p><p><b>Fable judge:</b> {html.escape(rn[1][1])}</p></div></div>
  </div>
  <details><summary>Original passage</summary><div class="orig">{md(src[p])}</div></details>
</article>''')

    head = open(os.path.join(HERE, "..", "report", "head.html")).read().replace("{{TITLE}}", cfg["title"])
    body = open(f"{SRC}/style.html").read() + open(f"{SRC}/body.html").read().replace("{{CMP}}", "\n".join(blocks))
    open(OUT, "w").write(head + "\n" + body)
    print(f"wrote {OUT}: {len(blocks)} comparisons")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
