"""#374 codemod: replace each `check(ALL_CHECKS[<int>], ...)` in stealth-check/t_abx.py with the name written out.

Usage: python codemod.py <path to t_abx.py>   (rewrites the file in place; rerunnable)

A call that fits in 120 columns keeps its line. A longer one gets the name on its own line(s), aligned with the first
argument, and the rest of the original line on the next. Continuation lines aligned to a bracket that opens in that
rest move by the same number of columns, so they stay aligned. Prints every ALL_CHECKS read it did not convert (loop
indexes, slices): those are edited by hand. Then re-parses the file and asserts that every check() call, in order,
reads the same name and passes the same other arguments as before.
"""
import ast
import io
import re
import sys
import tokenize

WIDTH = 120
path = sys.argv[1]
src = open(path, encoding="utf-8").read()
tree = ast.parse(src)
names = [e.value for e in next(n.value for n in tree.body if isinstance(n, ast.Assign)
                                and getattr(n.targets[0], "id", None) == "ALL_CHECKS").elts]


def lit(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def chunks(name, room):
    out, cur = [], ""
    for tok in re.findall(r"\S+\s*|\s+", name):
        if cur and len(lit(cur + tok)) > room:
            out.append(cur)
            cur = ""
        cur += tok
    return out + [cur]


def opener_lines(text):
    """Line number -> line where the innermost bracket open at that line's first token was opened."""
    out, stack, seen = {}, [], set()
    skip = {tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT}
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in skip:
            continue
        if tok.start[0] not in seen:
            seen.add(tok.start[0])
            if stack:
                out[tok.start[0]] = stack[-1]
        if tok.type == tokenize.OP and tok.string in "([{":
            stack.append(tok.start[0])
        elif tok.type == tokenize.OP and tok.string in ")]}":
            stack.pop()
    return out


def indent(line):
    return len(line) - len(line.lstrip(" "))


def calls(t):
    return sorted((c for c in ast.walk(t) if isinstance(c, ast.Call) and getattr(c.func, "id", None) == "check"),
                  key=lambda c: (c.lineno, c.col_offset))


def is_const_read(a):
    return (isinstance(a, ast.Subscript) and getattr(a.value, "id", None) == "ALL_CHECKS"
            and isinstance(a.slice, ast.Constant))


sites = [c for c in calls(tree) if c.args and is_const_read(c.args[0])]
assert len({c.lineno for c in sites}) == len(sites), "two converted calls on one line"
opener = opener_lines(src)
orig = src.split("\n")
lines = list(orig)
for call in reversed(sites):
    arg, name = call.args[0], names[call.args[0].slice.value]
    assert arg.lineno == arg.end_lineno
    i, col = arg.lineno - 1, arg.col_offset
    head, rest = lines[i][:col], lines[i][arg.end_col_offset:]
    old_rest_col = len(lines[i]) - len(rest[1:].lstrip())
    if len(head) + len(lit(name)) + len(rest) <= WIDTH:
        new = [head + lit(name) + rest]
        new_rest_col = len(new[0]) - len(rest[1:].lstrip())
    else:
        assert rest.startswith(","), (arg.lineno, rest)
        parts = [lit(c) for c in chunks(name, WIDTH - col - 1)]
        new = [head + parts[0]] + [" " * col + p for p in parts[1:]]
        new[-1] += ","
        if rest[1:].strip():
            new.append(" " * col + rest[1:].lstrip())
        new_rest_col = col
    shift, moved = old_rest_col - new_rest_col, set()
    for ln in range(arg.lineno + 1, call.end_lineno + 1):
        o, ind = opener.get(ln), indent(orig[ln - 1])
        if (o == arg.lineno and ind >= old_rest_col) or (o in moved and ind >= indent(orig[o - 1])):
            moved.add(ln)
            lines[ln - 1] = " " * (ind - shift) + orig[ln - 1].lstrip(" ")
    lines[i:i + 1] = new
out = "\n".join(lines)
open(path, "w", encoding="utf-8").write(out)

left = sorted(n.lineno for n in ast.walk(ast.parse(out))
              if isinstance(n, ast.Subscript) and getattr(n.value, "id", None) == "ALL_CHECKS")
print(f"converted {len(sites)} check(ALL_CHECKS[<int>]) calls; ALL_CHECKS reads left for hand edits at lines {left}")


def read(a):
    return names[a.slice.value] if is_const_read(a) else a.value if isinstance(a, ast.Constant) else ast.dump(a)


pairs = list(zip(calls(tree), calls(ast.parse(out)), strict=True))
assert all(read(o.args[0]) == read(n.args[0]) and ast.dump(ast.Tuple(o.args[1:] + o.keywords))
           == ast.dump(ast.Tuple(n.args[1:] + n.keywords)) for o, n in pairs)
print(f"check: each of the {len(pairs)} check() calls reads the same name and passes the same other arguments as before")
