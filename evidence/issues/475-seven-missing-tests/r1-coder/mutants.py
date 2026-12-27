"""#475: each new unit test passes on the unmodified abx code and fails with the mutant its issue section names, while
the file's other tests stay green under that mutant (the gap the follow-up found).

Run from the worktree root: python3 evidence/issues/475-seven-missing-tests/r1-coder/mutants.py
Each mutant edits one file under abx/abx/ and is undone with `git checkout -- <file>` before the next."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ABX = ROOT / "abx"

MUTANTS = [
    ("#151 name_cover fallback", "abx/abx/page.py",
     "        except CDPError:  # a node gone meanwhile: keep main's message",
     "        except ZeroDivisionError:  # a node gone meanwhile: keep main's message",
     "tests/test_cover.py",
     "test_tab_cover_keeps_mains_message_when_the_cover_cannot_be_read"),
    ("#214 M3 looked[:1]", "abx/abx/cli.py",
     "            for tab in looked:\n                if await doc_of(tab) == counted:",
     "            for tab in looked[:1]:\n                if await doc_of(tab) == counted:",
     "tests/test_challenge_count.py",
     "test_a_frame_challenge_that_clears_and_returns_in_the_same_frame_document_counts_again"),
    *[(f"#256 MAX_WAIT_S={v}", "abx/abx/pace.py", "MAX_WAIT_S = 540.0", f"MAX_WAIT_S = {v}",
       "tests/test_paced_refusal.py", "test_with_abx_max_wait_unset_an_act_sleeps_at_most_9_minutes")
      for v in ("0.0", "3.0", "3000.0")],
    ("#316 hand-off only for back and open", "abx/abx/cli.py",
     '        if d["type"] == "beforeunload" and not accept:',
     '        if d["type"] == "beforeunload" and not accept and self.args.command in ("back", "open"):',
     "tests/test_leave_site.py",
     "test_a_click_or_a_key_that_leaves_hands_off_as_back_and_open_do"),
    ("#382 start_status (0, 429)", "abx/abx/pace.py",
     'if kind == "open" or start_status not in (0, *BACKOFF_STATUS):',
     'if kind == "open" or start_status not in (0, 429):',
     "tests/test_status.py",
     "test_an_act_from_its_503_page_keeps_the_streak"),
]


def pytest(*args):
    p = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", *args], cwd=ABX, capture_output=True,
                       text=True)
    tail = [line for line in p.stdout.splitlines() if line.strip()][-1:]
    why = [line for line in p.stdout.splitlines() if line.startswith("E ")][:2]
    return p.returncode, (tail[0] if tail else p.stderr.strip()[-200:]), why


def main():
    rows, ok = [], True
    for label, rel, old, new, test_file, test in MUTANTS:
        path = ROOT / rel
        src = path.read_text()
        assert src.count(old) == 1, f"{label}: anchor not found once in {rel}"
        clean = pytest(test_file, "-k", test)
        try:
            path.write_text(src.replace(old, new))
            mutant_new = pytest(test_file, "-k", test)
            mutant_rest = pytest(test_file, "-k", f"not {test}")
        finally:
            subprocess.run(["git", "checkout", "--", rel], cwd=ROOT, check=True)
        good = clean[0] == 0 and mutant_new[0] == 1 and mutant_rest[0] == 0
        ok &= good
        rows.append((label, rel, test_file, test, clean, mutant_new, mutant_rest, good))
    for label, rel, test_file, test, clean, mutant_new, mutant_rest, good in rows:
        print(f"## {label}  ({rel})")
        print(f"new test: {test_file}::{test}")
        print(f"  unmodified code, new test   exit {clean[0]}: {clean[1]}")
        print(f"  mutant, new test            exit {mutant_new[0]}: {mutant_new[1]}")
        for line in mutant_new[2]:
            print(f"      {line[:160]}")
        print(f"  mutant, file's other tests  exit {mutant_rest[0]}: {mutant_rest[1]}")
        print(f"  {'OK' if good else 'UNEXPECTED'}: new test passes unmodified, fails under the mutant; others pass")
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "abx/abx"], cwd=ROOT, capture_output=True,
                           text=True).stdout
    print(f"abx/abx after the run: {'clean' if not dirty else dirty}")
    print(f"RESULT: {'all mutants caught' if ok and not dirty else 'NOT all mutants caught'}")
    return 0 if ok and not dirty else 1


if __name__ == "__main__":
    sys.exit(main())
