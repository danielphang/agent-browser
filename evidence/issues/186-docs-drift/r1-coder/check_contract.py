"""Check abx/tests/CONTRACT.md against the code (#186).

Usage: uv run --project abx python check_contract.py <CONTRACT.md>

Every table row whose signature cell holds a parameter list must list the same parameters, in the same order and with
the same `*` marker, as inspect.signature of the named function. The pick_new_tab row must not adopt an orphan page,
and the code must not either. Exit 0 when all hold, 1 otherwise.
"""
import importlib
import inspect
import re
import sys

from abx import chrome

MODULE = re.compile(r"^## abx/(\w+)\.py")
ROW = re.compile(r"^\| `([\w.]+)` \| `([^`]*)`")


def top_level_split(s):
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    return [p.strip() for p in parts + [cur] if p.strip()]


def contract_params(sig):
    """Parameter names in the first (...) of a signature cell, `*` kept, types and defaults dropped."""
    start, depth = sig.index("("), 0
    for end, ch in enumerate(sig[start:], start):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                break
    inner = sig[start + 1:end].replace("\\|", "|")
    return [p if p == "*" else re.split(r"[:=]", p)[0].strip() for p in top_level_split(inner)]


def code_params(obj):
    out, star = [], False
    for p in inspect.signature(obj).parameters.values():
        if p.name in ("self", "cls"):
            continue
        if p.kind is p.KEYWORD_ONLY and not star:
            out.append("*")
            star = True
        out.append(p.name)
    return out


def resolve(module, name):
    obj = importlib.import_module(f"abx.{module}")
    for part in name.split("."):
        obj = getattr(obj, part)
    return obj


def main(path):
    failures, module, rows = 0, None, {}
    for line in open(path, encoding="utf-8"):
        if m := MODULE.match(line):
            module = m.group(1)
        elif module and (m := ROW.match(line)):
            name, sig = m.groups()
            rows[name] = line
            if "(" not in sig:
                print(f"skip  {module}.{name}: {sig!r} has no parameter list")
                continue
            want, have = contract_params(sig), code_params(resolve(module, name))
            ok = want == have
            failures += not ok
            print(f"{'ok  ' if ok else 'FAIL'}  {module}.{name}: contract {want}" + ("" if ok else f" != code {have}"))
    lone_orphan = [{"targetId": "A", "type": "page"}, {"targetId": "N", "type": "page"}]
    code_adopts = chrome.pick_new_tab(lone_orphan[:1], lone_orphan, "A") is not None
    row_adopts = "no `openerId`, that one" in rows.get("pick_new_tab", "")
    ok = not code_adopts and not row_adopts
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  chrome.pick_new_tab lone orphan: code adopts={code_adopts}, "
          f"contract row adopts={row_adopts}")
    print(f"{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
