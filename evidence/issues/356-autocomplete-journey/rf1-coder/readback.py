"""#356 fix wave 1 (V356-1): SKILL.md's read-back for suggestion boxes, as written before and after this wave, applied to
the snapshot an agent takes after each way of filling an autocomplete.html field. `abx text` gives the page's own
answer (`<Field>: SFO / San Francisco, CA` or `<Field>: none`).

    ABX_IT_CDP_PORT=9353 ABX_IT_WEB_PORT=8883 ABX_IT_BASE=<dir> uv run --project abx python run_check.py <worktree> \
        readback.py:readback

before: the field holds the whole name (`combobox "<F>" = "<name>"`, or `StaticText "<name>"` on the line before).
after: before, and the list has closed (no `option` line, no airport line after the field, the field's line does not
say `expanded`)."""
import json
import re

SFO, NAMES = "San Francisco, CA (SFO)", ("San Francisco", "San Fernando", "San Felipe")


def readback(t):
    base = t.BASE + "/autocomplete.html"

    def run(*a):
        r = t.abx(*a)
        print(f"$ abx {' '.join(a)}\n[exit {r.code}] [{r.t1 - r.t0:.2f}s]\n{r.out}{('stderr: ' + r.err) if r.err else ''}")
        return r

    def judge(out, field):
        lines = out.splitlines()
        i = next(k for k, ln in enumerate(lines) if f'- combobox "{field}"' in ln)
        line = lines[i]
        holds = f'= "{SFO}"' in line or lines[i - 1].strip().startswith(f'- StaticText "{SFO}"')
        listed = [ln.strip() for ln in lines[i + 1:] if re.match(r"\s*- option ", ln)
                  or re.match(r'\s*- StaticText "(%s)' % "|".join(NAMES), ln)]
        return {"field_line": line.strip(), "listed": listed, "before": holds,
                "after": holds and not listed and "expanded" not in line}

    def case(tag, field, steps):
        print(f"\n===== {tag}: {field}")
        run("open", f"{base}?tag={tag}")
        s = run("snapshot")
        box = t.ref(s.out, "combobox", field)
        last = s
        for step in steps:
            a = [box if x == "BOX" else (t.ref(last.out, x[1], SFO) if isinstance(x, tuple) else x) for x in step]
            r = run(*a)
            if a[0] == "snapshot":
                last = r
        z = run("snapshot")
        page = dict(re.findall(r"\b(From|To|Stopover): ([^\n]*)", run("text").out))
        row = {"tag": tag, **judge(z.out, field), "page": page[field]}
        row["page_picked"] = row["page"] == "SFO / San Francisco, CA"
        rows.append(row)

    rows = []
    case("rbfromclick", "From", [("type", "BOX", "San F", "--settle"), ("snapshot",), ("click", ("ref", "option"))])
    case("rbtoclick", "To", [("type", "BOX", "San F", "--settle"), ("snapshot",), ("click", ("ref", "StaticText"))])
    case("rbfromkeys", "From", [("type", "BOX", "San F", "--settle"), ("press", "ArrowDown"), ("press", "Enter")])
    case("rbfromtyped", "From", [("type", "BOX", SFO, "--settle")])
    case("rbtotyped", "To", [("type", "BOX", SFO, "--settle")])
    case("rbvia", "Stopover", [("type", "BOX", "San F", "--settle"), ("snapshot",),
                               ("wait", "--text", "San Francisco", "--timeout", "5"), ("type", "BOX", SFO, "--clear")])
    print("\n===== ROWS")
    for r in rows:
        print(json.dumps(r))
    print(f"before agrees with the page: {sum(r['before'] == r['page_picked'] for r in rows)} of {len(rows)}")
    print(f"after agrees with the page: {sum(r['after'] == r['page_picked'] for r in rows)} of {len(rows)}")
