"""#475 verifier round 1: run each new unit test against mutants of abx's code, on a throwaway copy of the branch
(`git archive HEAD | tar -x -C <copy>`), so the worktree is never edited.

The coder's mutants (the ones each issue section names) run again, plus mutants of the verifier's own: other ways to
break the same behaviour. `want` says whether the new test should catch the mutant. A mutant is caught when the new
test fails under it; the unmutated copy must pass the new test first.

    python3 mutants_v.py <copy of the branch tree>
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

COPY = Path(sys.argv[1]).resolve()
ABX = COPY / "abx"

COVER = ("tests/test_cover.py", "test_tab_cover_keeps_mains_message_when_the_cover_cannot_be_read")
FRAME = ("tests/test_challenge_count.py",
         "test_a_frame_challenge_that_clears_and_returns_in_the_same_frame_document_counts_again")
WAIT = ("tests/test_paced_refusal.py", "test_with_abx_max_wait_unset_an_act_sleeps_at_most_9_minutes")
LEAVE = ("tests/test_leave_site.py", "test_a_click_or_a_key_that_leaves_hands_off_as_back_and_open_do")
S503 = ("tests/test_status.py", "test_an_act_from_its_503_page_keeps_the_streak")

DIALOG = '        if d["type"] == "beforeunload" and not accept:'
LOOP = "            for tab in looked:\n                if await doc_of(tab) == counted:"
STREAK = 'if kind == "open" or start_status not in (0, *BACKOFF_STATUS):'

# (label, file, old, new, test, want caught)
MUTANTS = [
    ("coder: name_cover catches ZeroDivisionError", "abx/abx/page.py", "        except CDPError:  # a node gone",
     "        except ZeroDivisionError:  # a node gone", COVER, True),
    ("verifier: name_cover re-raises the CDPError", "abx/abx/page.py",
     "        except CDPError:  # a node gone meanwhile: keep main's message\n            return \"\", True",
     "        except CDPError:  # a node gone meanwhile: keep main's message\n            raise", COVER, True),
    ("coder: forgetting loop reads only the page (looked[:1])", "abx/abx/cli.py", LOOP,
     LOOP.replace("in looked:", "in looked[:1]:"), FRAME, True),
    ("verifier: forgetting loop never forgets", "abx/abx/cli.py", LOOP,
     LOOP.replace("in looked:", "in ():"), FRAME, True),
    ("verifier: forgetting loop reads only the last frame looked at (looked[-1:])", "abx/abx/cli.py", LOOP,
     LOOP.replace("in looked:", "in looked[-1:]:"), FRAME, False),
    *[(f"{who}: MAX_WAIT_S = {v}", "abx/abx/pace.py", "MAX_WAIT_S = 540.0", f"MAX_WAIT_S = {v}", WAIT, True)
      for who, v in (("coder", "0.0"), ("coder", "3.0"), ("coder", "3000.0"), ("verifier", "530.0"),
                     ("verifier", "550.0"), ("verifier", "600.0"))],
    ("verifier: MAX_WAIT_S = 541.0 (inside the test's 535-545 s band: not expected to be caught)", "abx/abx/pace.py",
     "MAX_WAIT_S = 540.0", "MAX_WAIT_S = 541.0", WAIT, False),
    ("coder: Leave-site hand-off only for back and open", "abx/abx/cli.py", DIALOG,
     DIALOG.replace("not accept:", 'not accept and self.args.command in ("back", "open"):'), LEAVE, True),
    ("verifier: no Leave-site hand-off for click", "abx/abx/cli.py", DIALOG,
     DIALOG.replace("not accept:", 'not accept and self.args.command != "click":'), LEAVE, True),
    ("verifier: no Leave-site hand-off for press", "abx/abx/cli.py", DIALOG,
     DIALOG.replace("not accept:", 'not accept and self.args.command != "press":'), LEAVE, True),
    ("coder: start_status (0, 429)", "abx/abx/pace.py", STREAK, STREAK.replace("(0, *BACKOFF_STATUS)", "(0, 429)"),
     S503, True),
    ("verifier: start_status (0,)", "abx/abx/pace.py", STREAK, STREAK.replace("(0, *BACKOFF_STATUS)", "(0,)"),
     S503, True),
]


def pytest(test_file, k):
    """No bytecode cache: a mutant of the same length written in the same second as the last compile would otherwise
    run from the stale .pyc (CPython checks a source's size and whole-second mtime)."""
    for cache in (ABX / "abx").rglob("__pycache__"):
        shutil.rmtree(cache)
    p = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", test_file, "-k", k], cwd=ABX,
                       capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    tail = [line for line in p.stdout.splitlines() if line.strip()][-1:]
    why = [line for line in p.stdout.splitlines() if line.startswith("E ")][:1]
    return p.returncode, (tail[0] if tail else p.stderr.strip()[-200:]), why


def main():
    ok = True
    for label, rel, old, new, (test_file, test), want in MUTANTS:
        path = COPY / rel
        src = path.read_text()
        assert src.count(old) == 1, f"{label}: anchor not found once in {rel}"
        clean = pytest(test_file, test)
        try:
            path.write_text(src.replace(old, new, 1))
            mutant = pytest(test_file, test)
        finally:
            path.write_text(src)
        caught = mutant[0] == 1
        good = clean[0] == 0 and caught == want
        ok &= good
        print(f"## {label}  ({rel})")
        print(f"  new test {test_file}::{test}")
        print(f"  unmutated copy  exit {clean[0]}: {clean[1]}")
        print(f"  mutant          exit {mutant[0]}: {mutant[1]}")
        for line in mutant[2]:
            print(f"      {line[:160]}")
        print(f"  {'OK' if good else 'UNEXPECTED'}: {'caught' if caught else 'not caught'}"
              f" (expected {'caught' if want else 'not caught'})")
    print(f"RESULT: {'every mutant behaved as expected' if ok else 'UNEXPECTED results above'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
