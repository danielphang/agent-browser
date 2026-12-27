"""#461: compare regress.py's main run with its branch run, command by command. Refs, page timestamps and screenshot
paths are normalised. A row is `same`, `sorted-mark` (main's output differs only by a `sorted <value>` state),
`removed` (a command or option the branch removes), `usage-text` (both exit 2 and the error line differs only by
the removed options it lists) or `DIFFERS`. Usage: compare.py <main .jsonl> <branch .jsonl>"""
import json
import re
import sys

REMOVED = (["forward"], ["tabs"], ["wait", "--url"], ["--value"])


def norm(text):
    text = re.sub(r"\[f?\d*e\d+\]", "[eN]", text)
    text = re.sub(r"\bf?\d*e\d+\b(?= not | after |\b)", "eN", text)
    text = re.sub(r"\b\d{13}\b", "<ts>", text)
    return re.sub(r"^screenshot: .*$", "screenshot: <path>", text, flags=re.M)


def unsorted(text):
    text = re.sub(r" \(sorted [a-z]+\)", "", text)
    return re.sub(r", sorted [a-z]+\)", ")", text)


def removed(argv):
    return any(all(word in argv for word in words) for words in REMOVED)


main, branch = ([json.loads(ln) for ln in open(p)] for p in sys.argv[1:3])
assert [r["argv"][:1] for r in main] == [r["argv"][:1] for r in branch], "the runs sent different commands"
counts, slower = {}, []
for m, b in zip(main, branch):
    mo, bo, me, be = norm(m["stdout"]), norm(b["stdout"]), norm(m["stderr"]), norm(b["stderr"])
    if removed(m["argv"]):
        verdict = "removed"
    elif (m["exit"], mo, me) == (b["exit"], bo, be):
        verdict = "same"
    elif (m["exit"], unsorted(mo), me) == (b["exit"], bo, be) and "sorted " in mo:
        verdict = "sorted-mark"
    elif m["exit"] == b["exit"] == 2 and mo == bo and me.strip() and be.strip() and re.sub(
            r" --(url|value)\b", "", me.strip().splitlines()[-1]) == be.strip().splitlines()[-1]:
        verdict = "usage-text"
    else:
        verdict = "DIFFERS"
    counts[verdict] = counts.get(verdict, 0) + 1
    slower.append(b["secs"] - m["secs"])
    print(f"{verdict:11} {m['step']:10} abx {' '.join(m['argv'])}  exit main={m['exit']} branch={b['exit']}  "
          f"secs main={m['secs']} branch={b['secs']}")
    if verdict != "same":
        for label, a, z in (("stdout", mo, bo), ("stderr", me, be)):
            if a != z:
                print(f"    main {label}:   " + a.strip().replace("\n", "\n    | ")[:3000])
                print(f"    branch {label}: " + z.strip().replace("\n", "\n    | ")[:3000])
print(f"SUMMARY: {len(main)} commands; " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
      + f"; branch slower than main by at most {max(slower):.2f} s on one command")
