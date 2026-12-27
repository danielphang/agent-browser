"""#461: drop the removed checks' names from t_abx.py's ALL_CHECKS, rename the rewritten ones, and fill each freed
slot with one of the names that ended the list, so no name below the list's end changes index and an open PR that
appends names conflicts at the end. Renumbers the moved names' call sites, then proves each literal-index call site
reads the same name as before (or its new name). Usage: relist.py <t_abx.py>; writes it in place."""
import ast
import re
import sys
import textwrap
from pathlib import Path

REMOVED = [222, 223, 224, 225, 288, 291, 292, 293, 294]
RENAMED = {
    279: "tabs journey: four `click`s on Next tab (target=_blank) from chain.html?n=1 each print `new tab:` and then "
         "url= of the next chain page, and four `back`s from chain.html?n=5 each print `closed tab:` and then url= of "
         "the page before it, the last chain.html?n=1 (#361)",
    289: "wait --gone: text that stays on the page times out with exit 1, naming the text; `wait` with no option, or "
         "with two, exits 2 (#348)",
    290: "wait --gone: the probe counts no click, key, mouse move or wheel during the wait (#348)",
    295: "table sort: on 3 of 3 fresh loads of table.html the 10 Points values `text` prints after one click on the "
         "Points header's button rise, and after a second click fall from a value at least the largest the first "
         "click showed (#353)",
    296: "grid rows: on table.html with its Season scoring table in a <form> holding two hidden inputs named "
         "shadowRoot, and on another load one named parentNode (the table then sets aria-rowcount=121), the snapshot "
         "exits 0 and lists that table as `(121 rows)` and the Players grid as `(rows 1-30 of 500)` (#353)",
    299: "wait --ref: on waitstate.html, `wait --ref <Continue> --state enabled` and, after `click` Fare details, "
         "`wait --ref <Fare details> --state expanded` each start before the page's logged change and exit 0 at most "
         "0.5 s after it, 3 of 3 fresh loads (#349)",
    300: "wait --ref: a wait that times out exits 1 naming the state the ref is in (`--state collapsed` on the expanded "
         "Fare details the click focused); `wait --ref` without `--state` exits 2 (#349)",
}
SITE = re.compile(r"ALL_CHECKS\[(\d+)\]")


def checks(src):
    """(the ALL_CHECKS list node, its names)."""
    node = next(n for n in ast.parse(src).body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    return node, [ast.literal_eval(e) for e in node.value.elts]


def entry(text):
    """`text` as the list writes a name: implicit concatenation, 4-space indent, lines up to 120 columns."""
    parts = textwrap.wrap(text, width=114, break_long_words=False, break_on_hyphens=False, drop_whitespace=False)
    for k in range(1, len(parts)):  # a line ends in its space, as the list's other names do
        if parts[k].startswith(" "):
            parts[k - 1], parts[k] = parts[k - 1] + " ", parts[k][1:]
    lines = ['    "' + part.replace("\\", "\\\\").replace('"', '\\"') + '"' for part in parts]
    out = "\n".join(lines) + ",\n"
    assert ast.literal_eval("(" + out + ")")[0] == text, text
    return out


def main(path):
    path = Path(path)
    src = path.read_text()
    node, names = checks(src)
    lines = src.splitlines(keepends=True)
    first = min(REMOVED)
    elts = node.value.elts
    # every entry from the first removed one on starts and ends on lines of its own
    for e in elts[first:]:
        assert lines[e.lineno - 1][:e.col_offset].strip() == "" and lines[e.end_lineno - 1].rstrip().endswith(","), e.lineno
    segment = {i: "".join(lines[e.lineno - 1:e.end_lineno]) for i, e in enumerate(elts) if i >= first}
    assert all(ast.literal_eval("(" + segment[i] + ")")[0] == names[i] for i in segment)

    tail = list(range(len(names) - len(REMOVED), len(names)))
    assert not set(tail) & set(REMOVED) and not set(tail) & set(RENAMED)
    moved = dict(zip(tail, REMOVED))  # old index -> new index
    order = [i for i in range(len(names)) if i not in tail]
    order = [next(t for t, h in moved.items() if h == i) if i in REMOVED else i for i in order]
    new_names = [RENAMED.get(i, names[i]) for i in order]

    body = "".join(entry(RENAMED[i]) if i in RENAMED else segment[i] for i in order[first:])
    head = "".join(lines[:elts[first].lineno - 1])
    rest = "".join(lines[elts[-1].end_lineno:])
    out = head + body + rest

    before = [int(m) for m in SITE.findall(src)]
    assert not set(before) & set(REMOVED), "a call site still reports a removed check"
    out = SITE.sub(lambda m: f"ALL_CHECKS[{moved.get(int(m.group(1)), int(m.group(1)))}]", out)
    after = [int(m) for m in SITE.findall(out)]

    _, got = checks(out)
    assert got == new_names and len(got) == len(names) - len(REMOVED)
    assert len(before) == len(after)
    for old, new in zip(before, after):
        assert got[new] == RENAMED.get(old, names[old]), (old, new)
    path.write_text(out)
    print(f"{len(names)} names -> {len(got)}; removed {REMOVED}; moved {moved}; renamed {sorted(RENAMED)}; "
          f"{len(after)} literal-index call sites each read the same name (or its new one)")


if __name__ == "__main__":
    main(sys.argv[1])
