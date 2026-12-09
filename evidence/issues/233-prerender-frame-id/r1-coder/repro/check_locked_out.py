"""Test code: the changed t_abx.py check() helper, lifted from the harness source with its globals stubbed. A
locked_out check reads NOT-EXERCISED only with the screen locked; unlocked it is judged as before; focus checks keep
their rule; locked_out never turns a FAIL into a PASS."""
import ast
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_text()
fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "check")
for bundle in ("com.apple.loginwindow", "com.apple.Terminal"):
    ns = {"PRE_FRONT": {"bundle": bundle}, "RESULTS": []}
    exec(compile(ast.Module([fn], []), "t_abx.check", "exec"), ns)
    for name, ok, locked_out in [("prerender: x", False, True), ("prerender: x", True, True), ("prerender: x", False, False),
                                 ("prerender: x", True, False), ("focus: y", True, False), ("type: z", False, False)]:
        ns["RESULTS"].clear()
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            ns["check"](name, ok, "d", "D", locked_out=locked_out)
        print(f"{bundle:22s} name={name!r:15s} ok={ok!s:5s} locked_out={locked_out!s:5s} -> {ns['RESULTS'][0][0]}")
