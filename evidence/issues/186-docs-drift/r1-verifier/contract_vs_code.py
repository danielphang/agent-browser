"""Verifier's own check (independent of r1-coder/check_contract.py): every signature row in abx/tests/CONTRACT.md
against the code it names, comparing parameter names, kinds (positional / keyword-only) and default values, then the
behaviour the three rows #186 changed. Usage: uv run --project abx python contract_vs_code.py <CONTRACT.md> <abx dir>"""
import ast
import importlib
import inspect
import random
import re
import sys
import tempfile
import time
from pathlib import Path

contract, abx_dir = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(abx_dir))
fails = 0


def report(ok, what):
    global fails
    fails += not ok
    print(("ok    " if ok else "FAIL  ") + what)


def top_level_split_arrow(sig):
    """'(a, b) -> X' -> '(a, b)', respecting brackets."""
    depth = 0
    for i, c in enumerate(sig):
        depth += c in "([{"
        depth -= c in ")]}"
        if depth == 0 and c == ")":
            return sig[: i + 1]
    raise ValueError(sig)


module = None
for line in contract.read_text().splitlines():
    if m := re.match(r"## abx/(\w+)\.py", line):
        module = importlib.import_module(f"abx.{m.group(1)}")
        continue
    if not (module and (m := re.match(r"\| `([\w.]+)` \| `([^`]*)` \|", line))):
        continue
    name, sig = m.group(1), m.group(2).replace("\\|", "|")
    obj = module
    for part in name.split("."):
        obj = getattr(obj, part)
    if "(" not in sig:
        print(f"skip  {module.__name__}.{name}: {sig!r} has no parameter list")
        continue
    params = top_level_split_arrow(sig[sig.index("("):])
    fn = ast.parse(f"def f{params}: pass").body[0].args
    want = [(a.arg, "pos") for a in fn.posonlyargs + fn.args] + [(a.arg, "kw") for a in fn.kwonlyargs]
    want_defaults = dict(zip([a.arg for a in fn.args][len(fn.args) - len(fn.defaults):], fn.defaults))
    want_defaults |= {a.arg: d for a, d in zip(fn.kwonlyargs, fn.kw_defaults) if d is not None}
    code_sig = inspect.signature(obj)
    got = [(p.name, "kw" if p.kind is p.KEYWORD_ONLY else "pos") for p in code_sig.parameters.values()
           if p.name not in ("self", "cls")]
    ok = want == got
    for p, node in want_defaults.items():
        cp = code_sig.parameters.get(p)
        expected = eval(ast.unparse(node), {**vars(module), "time": time})
        if cp is None or cp.default != expected:
            ok = False
            print(f"      default {p}: contract {ast.unparse(node)} != code {cp and cp.default!r}")
    for p in code_sig.parameters.values():
        if p.default is not p.empty and p.name not in want_defaults and p.name in dict(want):
            ok = False
            print(f"      default {p.name}: code has {p.default!r}, contract has none")
    report(ok, f"{module.__name__}.{name}: contract {want} vs code {got}")

# behaviour of the three rows #186 changed
from abx import chrome, pace  # noqa: E402

orphan = [{"targetId": "new", "type": "page"}]  # one new page, no openerId (a user's Cmd+T tab)
report(chrome.pick_new_tab([], orphan, "mine") is None, "pick_new_tab: a lone orphan page is not adopted (-> None)")
row = next(l for l in contract.read_text().splitlines() if l.startswith("| `pick_new_tab`"))
report("no `openerId`, that one" not in row and "never an orphan" in row,
       "pick_new_tab CONTRACT row text: no lone-orphan adoption clause, says 'never an orphan'")
row = next(l for l in contract.read_text().splitlines() if l.startswith("| `Pacer.response`"))
report("landed_domain" in row and "longest wait" in row, "Pacer.response CONTRACT row text: names landed_domain and the longest wait")
ours = [{"targetId": "o", "type": "page", "openerId": "mine"}, {"targetId": "x", "type": "page", "openerId": "other"}]
report(chrome.pick_new_tab([], ours, "mine") == "o", "pick_new_tab: the page whose openerId is ours is picked")
report(chrome.pick_new_tab([], ours[1:], "mine") is None, "pick_new_tab: a page opened by another target -> None")

with tempfile.TemporaryDirectory() as d:
    now = [1000.0]
    p = pace.Pacer(Path(d) / "pacing.json", clock=lambda: now[0], sleep=lambda s: None, rng=random.Random(1), env={})
    w1 = p.response("a.test", 429, "b.test")
    report(w1 >= 120 and p.next_allowed("a.test") >= now[0] + 120 and p.next_allowed("b.test") >= now[0] + 120,
           f"Pacer.response 429 with landed_domain: holds both domains (wait {w1:.1f}s)")
    w2 = p.response("a.test", 429, "b.test")
    report(w2 >= 240, f"Pacer.response: consecutive count persisted, second wait doubles ({w2:.1f}s)")
    report(p.response("a.test", 200, "b.test") == 0, "Pacer.response 200: returns 0")
    w3 = p.response("b.test", 429)
    report(120 <= w3 <= 144, f"Pacer.response 200 reset b.test's streak too (next 429 on b alone waits {w3:.1f}s)")
    before = (Path(d) / "pacing.json").read_text()
    report(p.response("localhost", 429, "127.0.0.1") == 0 and (Path(d) / "pacing.json").read_text() == before,
           "Pacer.response: both pace_skipped -> 0 and nothing recorded")

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
