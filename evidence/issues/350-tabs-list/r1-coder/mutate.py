"""Mutation check for the #350 unit tests: apply each mutation to a copy of cli.py, run tests/test_tabs.py, restore."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
CLI = ROOT / "abx" / "cli.py"
ORIG = CLI.read_text()
PY = sys.argv[2]


def pytest():
    return subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_tabs.py"], cwd=ROOT,
                          capture_output=True, text=True, env={"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin"})


MUTATIONS = {
    "every page target listed (no chain filter)": (
        "        chain = [self.tab.target_id]\n        while (opener := pages[chain[-1]].get(\"openerId\")) in pages:\n            chain.append(opener)\n",
        "        chain = [self.tab.target_id]\n        while (opener := pages[chain[-1]].get(\"openerId\")) in pages:\n            chain.append(opener)\n        chain += [t for t in pages if t not in chain]\n"),
    "siblings left out (chain only)": (
        "            if tid in chain:\n                for child in [c for c, info in pages.items() if info.get(\"openerId\") == tid]:\n",
        "            if tid in chain:\n                for child in [c for c, info in pages.items() if info.get(\"openerId\") == tid and c in chain]:\n"),
    "siblings' own tabs listed (whole subtree)": (
        "            if tid in chain:\n", "            if True:\n"),
    "no current marker": ('(" (current)" if tid == chain[0] else "")', '""'),
    "chain printed current first (no reversal of order)": (
        "        self.lines += tree(chain[-1], 0)\n",
        "        self.lines += [f\"- {pages[t]['url']} · {pages[t]['title']}\" for t in chain]\n"),
    "tabs paced like an act": (
        "        self.lines += tree(chain[-1], 0)\n",
        "        self.pacer.before(pace.domain_of(pages[chain[0]][\"url\"]))\n        self.lines += tree(chain[-1], 0)\n"),
    "tabs reads the current page's location": (
        "        self.lines += tree(chain[-1], 0)\n",
        "        await self.tab.location()\n        self.lines += tree(chain[-1], 0)\n"),
}
try:
    for name, (old, new) in MUTATIONS.items():
        assert ORIG.count(old) == 1, name
        CLI.write_text(ORIG.replace(old, new))
        r = pytest()
        tail = [l for l in r.stdout.splitlines() if l.startswith("FAILED") or " passed" in l or " failed" in l]
        print(f"== mutation: {name}\n   pytest exit {r.returncode} ({'caught' if r.returncode else 'NOT CAUGHT'})")
        for l in tail:
            print("   " + l)
finally:
    CLI.write_text(ORIG)
r = pytest()
print(f"== unmutated: pytest exit {r.returncode}: {r.stdout.strip().splitlines()[-1]}")
