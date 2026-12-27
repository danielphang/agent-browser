"""One row per `text`/`click`/`wait` command in a removed.py log: the command, its exit code, its first line, the text lines."""
import sys
for path in sys.argv[1:]:
    lines = open(path).read().splitlines()
    print("##", path.rsplit("/", 1)[1])
    i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("#####"):
            print(l)
        if l.startswith("$ [") and any(f"] abx {c}" in l for c in ("text", "click", "wait")):
            j, body = i + 1, []
            while not lines[j].startswith("exit="):
                body.append(lines[j]); j += 1
            txt = [b for b in body[1:] if b and not b.startswith(("url=", "screenshot:"))]
            print(f"  {l.split('] abx ', 1)[1]:<44} -> {lines[j]} {(body[0] if body else '')!r} text={txt}")
            i = j
        i += 1
