"""#185 verifier: mutation runs for abx/tests/test_hung_page.py, anchored on text (not line numbers).
Usage: python3 mutate.py <exported tree root>   (a `git archive HEAD` copy, never a checkout: it edits abx/abx/cli.py).
Each mutation edits cli.py, runs the new test file, records which tests failed, then restores the original bytes."""
import pathlib
import subprocess
import sys

root = pathlib.Path(sys.argv[1])
cli = root / "abx" / "abx" / "cli.py"
orig = cli.read_text()

REDACT = '''    if run.args.command == "type":
        args["text"] = f"<{len(args['text'])} chars>"
'''
TIMEOUT = '''        except TimeoutError:  # e.g. a JS dialog opened while no action was running (abx only answers its own, #11)
            return [f'error: page not responding (JS dialog open, or page hung) — ask the user to check the '
                    f'"{self.agent}" window, then continue'] + self.lines, 3
'''
MUTATIONS = {
    "redaction-removed (issue's cli.py:661-662)": (REDACT, ""),
    "redaction-wrong-length": (REDACT, REDACT.replace("len(args['text'])", "len(args['text']) + 1")),
    "redaction-keeps-text-under-another-key": (REDACT, REDACT + '        args["raw"] = run.args.text\n'),
    "redaction-keeps-a-prefix": (REDACT, REDACT.replace('f"<{len', 'args["text"][:2] + f"<{len')),
    "timeout-branch-removed (issue's cli.py:213-215)": (TIMEOUT, ""),
    "timeout-branch-exit-1": (TIMEOUT, TIMEOUT.replace("self.lines, 3", "self.lines, 1")),
    "timeout-message-without-agent": (TIMEOUT, TIMEOUT.replace('"{self.agent}" window', 'agent window')),
    "timeout-message-reworded": (TIMEOUT, TIMEOUT.replace("page not responding", "page hung")),
}

assert orig.count(REDACT) == 1 and orig.count(TIMEOUT) == 1, "anchors not found exactly once"
killed = 0
try:
    for name, (old, new) in MUTATIONS.items():
        cli.write_text(orig.replace(old, new, 1))
        r = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", "-rf", "tests/test_hung_page.py"],
                           cwd=root / "abx", capture_output=True, text=True)
        failed = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
        killed += r.returncode != 0
        print(f"===== {name}: pytest exit={r.returncode} -> {'KILLED' if r.returncode else 'SURVIVED'}")
        print("\n".join(failed) or "(no test failed)")
        print(r.stdout.strip().splitlines()[-1])
finally:
    cli.write_text(orig)
print(f"===== {killed}/{len(MUTATIONS)} mutations killed; cli.py restored: {cli.read_text() == orig}")
r = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_hung_page.py"],
                   cwd=root / "abx", capture_output=True, text=True)
print(f"===== unmutated control: pytest exit={r.returncode}: {r.stdout.strip().splitlines()[-1]}")
