"""#171 fix wave 1: `abx back` through the real CLI on local pages, once per abx tree (main, tests commit, fix).

Usage: python3 repro_rf1.py <abx project dir> <label> <out.jsonl>
Harness: ../r1-verifier/repro_v.py's (throwaway Chrome on 9346, ABX_PACE=0, this worktree's stealth-check/server.py on
8786 serving stealth-check/www plus www-extra/ here, every GET logged; one JSON line per run, transcript next to OUT).
Scenarios, 3 runs each:
  F (V1, the new t_abx check): open back.html?nostore (2 s, no-store), open backframe.html (sets a cookie; its
    cross-site iframe's beforeunload holds 1.5 s), back must print url=S and the server must see S twice.
  A (the issue's route): back.html?nostore, click "Next page" (sets a cookie), back prints url=S, S fetched twice.
  G (Chrome drops the back): back.html, open leaveguard.html, click "Arm" (user activation), back: "Leave site?" is
    dismissed (abx's default), the tab stays; back prints the dialog line and url=leaveguard.html. Then
    `abx open --dialog accept` leaves the guarded page (not recorded) so the next scenario can open.
  H (same document, same URL): back.html, open samepush.html, click "Add entry" (pushState with its own URL), back
    prints url=samepush.html (title back to "Same URL entry").
  I (same document, #hash): back.html, click "Same-page link", back prints url=back.html.
  J (back/forward cache): back.html (fast), click "Next page, no cookie", back prints url=back.html (restored).
"""
import sys

V = __file__.replace("rf1-coder/repro_rf1.py", "r1-verifier/repro_v.py")
exec(compile(open(V).read().split("www = RUN")[0], V, "exec"))
HERE = pathlib.Path(__file__).resolve().parent


def run(name, i, start, steps, want, then=()):
    """Open `start`, run `steps` (("open", url) or ("click", role, name) on the current page), then back, then `then`
    (abx arguments, not recorded: G leaves the guarded page with --dialog accept so the next scenario can open)."""
    o, _ = abx("open", start)
    exits = [o.returncode]
    for step in steps:
        if step[0] == "open":
            p, _ = abx("open", step[1])
        else:
            s, _ = abx("snapshot")
            p, _ = abx("click", ref(s.stdout, step[1], step[2]))
        exits.append(p.returncode)
    b, secs = abx("back")
    exits.append(b.returncode)
    line = url_line(b.stdout) or ""
    emit({"scenario": name, "run": i, "exits": exits, "back_url_line": line,
          "back_prints_want": line.startswith(f"url={want} title="), "back_secs": round(secs, 2),
          "server_gets_of_start": gets(start[len(BASE):]), "back_stdout": b.stdout})
    if then:
        abx(*then)


www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
for extra in (HERE / "www-extra").glob("*"):
    shutil.copy(extra, www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(POSTLOG), str(WEB),
                        str(HDRLOG)])
try:
    time.sleep(1)
    for i in range(1, 4):
        s = f"{BASE}/back.html?nostore&rf=F{i}"
        run("F: V1, cross-site iframe's beforeunload holds 1.5 s (backframe.html), slow no-store S", i, s,
            [("open", f"{BASE}/backframe.html")], s)
        s = f"{BASE}/back.html?nostore&rf=A{i}"
        run("A: issue route, slow no-store S, Next page sets a cookie", i, s, [("click", "link", "Next page")], s)
        run('G: "Leave site?" dismissed, Chrome drops the back', i, f"{BASE}/back.html?rf=G{i}",
            [("open", f"{BASE}/leaveguard.html?rf={i}"), ("click", "button", "Arm")], f"{BASE}/leaveguard.html?rf={i}",
            then=("open", f"{BASE}/back.html?rf=G{i}left", "--dialog", "accept"))
        run("H: same document, entry pushed with the same URL", i, f"{BASE}/back.html?rf=H{i}",
            [("open", f"{BASE}/samepush.html?rf={i}"), ("click", "button", "Add entry")], f"{BASE}/samepush.html?rf={i}")
        s = f"{BASE}/back.html?rf=I{i}"
        run("I: same document, #hash", i, s, [("click", "link", "Same-page link")], s)
        s = f"{BASE}/back.html?rf=J{i}"
        run("J: back/forward cache, fast page", i, s, [("click", "link", "Next page, no cookie")], s)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
