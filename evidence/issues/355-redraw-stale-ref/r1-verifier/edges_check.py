"""#355 r1 verifier: false refusals and the redraw-during-the-act window, main vs branch.

    ABX_IT_CDP_PORT=9341 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=$TMPDIR/abx-it-355v2 uv run --project abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/r1-verifier/edges_check.py:<edges|race>

<tree> is the worktree (the branch) or a copy of the tests commit (main's abx). Pages are served from pages/ on 8792.
Prints ROW lines; asserts nothing (the verdict compares the two trees' rows)."""
import functools
import http.server
import re
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = 8792
URL = f"http://127.0.0.1:{PORT}"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(fn):
    def run(t):
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT),
                                              functools.partial(Quiet, directory=str(HERE / "pages")))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            fn(t)
        finally:
            srv.shutdown()
    return run


def log(t):
    return re.search(r"clicks=(.*?) end", t.abx("text").out)[1]


@serve
def upload(t):
    """Upload into a file input with no label (Chrome names it "Choose File"), then again: with the first snapshot's
    ref, and with the ref of a snapshot taken after the first upload."""
    up = HERE / "pages" / "upload.txt"
    for fresh in (False, True):
        t.abx("open", f"{URL}/edges.html?fresh={fresh}")
        s = t.abx("snapshot")
        fr = t.ref(s.out, "button", "Choose File")
        u1 = t.abx("upload", fr, str(up))
        s2 = t.abx("snapshot")
        line = next((l.strip() for l in s2.out.splitlines() if l.strip().startswith("- button") and "Choose" in l), "")
        fr2 = t.ref(s2.out, "button", "Choose File") if fresh else fr
        u2 = t.abx("upload", fr2 or "e0", str(up))
        print(f"ROW upload-twice fresh_snapshot={fresh} {fr}->{fr2} first={u1.code} {u1.line1[:60]!r} "
              f"after-upload-line={line!r} second={u2.code} {u2.line1[:120]!r}", flush=True)


@serve
def edges(t):
    t.abx("open", f"{URL}/edges.html")
    s = t.abx("snapshot")
    print(s.out, flush=True)
    for role, name, ref, _ in t.refs(s.out):
        if role in {"button", "link"} and name not in ("Following", "Choose File"):
            c = t.abx("click", ref)
            print(f"ROW click {role} {name[:40]!r} {ref} exit={c.code} {c.line1[:120]!r}", flush=True)
    print(f"ROW log {log(t)}", flush=True)
    # hover, then click, a button that shows another word while the pointer is on it
    t.abx("open", f"{URL}/edges.html")
    s = t.abx("snapshot")
    b = t.ref(s.out, "button", "Following")
    h, c = t.abx("hover", b), t.abx("click", b)
    print(f"ROW hover-then-click Following {b} hover={h.code} click={c.code} {c.line1[:120]!r} log={log(t)}", flush=True)
    # type twice into a field whose name includes its own value (aria-labelledby names itself)
    q = t.ref(s.out, "textbox", "Quantity 2")
    a1, a2 = t.abx("type", q, "5", "--clear"), t.abx("type", q, "7", "--clear")
    print(f"ROW type-twice 'Quantity 2' {q} first={a1.code} {a1.line1[:80]!r} second={a2.code} {a2.line1[:120]!r}",
          flush=True)
    # upload twice into a file input with no label
    up = HERE / "pages" / "upload.txt"
    fi = [(role, n, r) for role, n, r, _ in t.refs(s.out) if r and role not in ("button", "link", "textbox",
                                                                              "combobox", "heading", "StaticText")]
    print(f"ROW other-refs {fi}", flush=True)
    fr = next((r for role, n, r in fi if "file" in n.lower() or role == "button" and not n), None)
    u1 = t.abx("upload", fr or "e0", str(up))
    u2 = t.abx("upload", fr or "e0", str(up))
    print(f"ROW upload-twice {fr} first={u1.code} {u1.line1[:80]!r} second={u2.code} {u2.line1[:120]!r}", flush=True)
    # select twice in a select with no label
    sel = next((r for role, n, r, _ in t.refs(s.out) if role == "combobox"), None)
    names = [n for role, n, r, _ in t.refs(s.out) if role == "combobox"]
    x1 = t.abx("select", sel, "Business")
    x2 = t.abx("select", sel, "First")
    print(f"ROW select-twice combobox name={names} {sel} first={x1.code} {x1.line1[:80]!r} second={x2.code} "
          f"{x2.line1[:120]!r}", flush=True)


@serve
def race(t):
    """rerender.html?mode=reuse with a slower fake fetch: snapshot, tick Waterproof, then at once click the old ref of
    Product 3. Where the redraw lands between abx's last name check and its press, the press is on Product 6."""
    for delay in [int(d) for d in __import__("os").environ.get("RACE_DELAYS", "1500,2000,2500,3000").split(",")]:
        for i in range(int(__import__("os").environ.get("RACE_N", "1"))):
            t.abx("open", f"{URL}/race.html?mode=reuse&delay={delay}&i={i}")
            s = t.abx("snapshot")
            old = t.ref(s.out, "link", "Product 3")
            f = t.abx("click", t.ref(s.out, "checkbox", "Waterproof"))
            c = t.abx("click", old)
            time.sleep(max(0, delay / 1000 - 1))
            page = re.search(r"(mode=.*? end)", t.abx("text").out)[1]
            print(f"ROW race delay={delay} filter={f.code} [{f.t1 - f.t0:.2f}s] click={c.code} [{c.t1 - c.t0:.2f}s] "
                  f"{c.line1[:90]!r} page: {page}", flush=True)


@serve
def big(t):
    """Long tasks while `click` acts on a contenteditable that holds 4000 paragraphs (12 000 elements). A long task
    that starts before the first mousemove of the click, and after the snapshot's own, is abx's work before input."""
    for i in range(3):
        t.abx("open", f"{URL}/big.html?i={i}")
        s = t.abx("snapshot")
        ed = t.ref(s.out, "textbox", "Message body")
        time.sleep(3)
        c = t.abx("click", ed)
        time.sleep(1)
        out = t.abx("text", "--max", "3000000").out
        m = re.search(r"firstmove=(\d+) down=(\d+) tasks=(\[.*?\]) end", out)
        first, tasks = int(m[1]), __import__("json").loads(m[3])
        before = [x for x in tasks if first - 2500 <= x[0] <= first]
        print(f"ROW big run={i} click={c.code} [{c.t1 - c.t0:.2f}s] {c.line1[:60]!r} firstmove={first} down={m[2]} "
              f"longtasks_in_2.5s_before_firstmove={before} all={tasks}", flush=True)


@serve
def cost(t):
    """big-cost.html runs MISSING_WORDS_JS (copied from abx.page) on its 4000-paragraph editor 5 times in page script
    and prints each run's time: the main-thread time one name check takes on that ref."""
    for i in range(3):
        t.abx("open", f"{URL}/big-cost.html?i={i}")
        out = t.abx("text", "--max", "3000000").out
        print(f"ROW cost load={i} {re.search(r'cost_ms=.*? end', out)[0]}", flush=True)
