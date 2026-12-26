"""Break one behaviour of stealth-check/www/shop/ at a time and run check_shop against it; restore the files.

    uv run --project abx python <this file> <worktree>   (lane ports: CDP 9351, web 8881, base $TMPDIR/abx-it-359)

Each mutation should fail the checks named beside it and no other. Adapted from
evidence/issues/362-wizard-journey/r1-coder/mutate.py."""
import os
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
shop = root / "stealth-check" / "www" / "shop"
here = Path(__file__).resolve().parent
MUTATIONS = [  # (name, checks it should fail, file, old text, new text)
    ("the price filter ignores Maximum price", [258], "index.html",
     "&& !(params.get('max') && p.price > +params.get('max'))", ""),
    ("Sort by is ignored: the list stays in Featured order, so page 2 lacks product 37", [258, 259, 261], "index.html",
     ".sort(ORDER[sort])", ".sort(ORDER.featured)"),
    ("the product page sends a GET for cart.html when it loads", [259], "product.html",
     "form.product.value = p.id;", "form.product.value = p.id; fetch(`cart.html?product=${p.id}`);"),
    ("the search box writes the URL on each key, so `type` changes the page's url", [260], "index.html",
     "$('sort').addEventListener", "search.q.addEventListener('input', () => edit(params => params.set('q', "
     "search.q.value)));\n$('sort').addEventListener"),
    ("the product page loads no probe", [261], "product.html", "<script src=../probe.js></script>", ""),
]
originals = {name: (shop / name).read_text() for name in ("index.html", "product.html")}
env = dict(os.environ, ABX_IT_CDP_PORT="9351", ABX_IT_WEB_PORT="8881",
           ABX_IT_BASE=str(Path(os.environ["TMPDIR"]) / "abx-it-359"))
try:
    for name, want, file, old, new in MUTATIONS:
        assert originals[file].count(old) == 1, old
        (shop / file).write_text(originals[file].replace(old, new))
        p = subprocess.run(["uv", "run", "--project", str(root / "abx"), "python", str(here / "run_check.py"), str(root),
                            "check_shop"], env=env, capture_output=True, text=True, cwd=root)
        (shop / file).write_text(originals[file])
        lines = [line for line in p.stdout.splitlines() if line.startswith(("PASS", "FAIL"))]
        failed = [258 + i for i, line in enumerate(lines) if line.startswith("FAIL")]
        print(f"== mutation: {name}\n   {file}\n-  {old}\n+  {new}\nexit {p.returncode}; FAIL checks {failed}; want "
              f"{want}: {'as expected' if failed == want else 'UNEXPECTED'}", flush=True)
        for line in lines:
            print("   " + line[:600], flush=True)
finally:
    for file, text in originals.items():
        (shop / file).write_text(text)
