"""`slim.py` moves an issue's bulky raw evidence to a folder outside git and cuts long logs to an excerpt, and
`gate.py` still counts a moved file as evidence while its MANIFEST.tsv row and raw file exist."""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "dev-skills" / "devel-workflow" / "scripts"

RUN = (["INFO frontmost before launch: pid=1 bundle=com.apple.Terminal", "INFO chrome 150"]
       + [f"PASS check {i} — fine" for i in range(100)]
       + ["PASS focus: click leaves the user's app in front — Terminal",
          "FAIL wait: popup is adopted — timeout",
          "NOT-EXERCISED frontmost after open — screen locked"]
       + [f"PASS later {i} — fine" for i in range(100)]
       + ["SUMMARY: 201 PASS, 1 FAIL"])


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def issue(tmp_path, files):
    root = tmp_path / "evidence" / "issues" / "7-example"
    for name, content in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(content if isinstance(content, bytes) else content.encode())
    return root


def run(script, *args, raw):
    done = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True,
                          env={"PATH": "/usr/bin:/bin", "ABX_EVIDENCE_RAW": str(raw)})
    return done.returncode, done.stdout


def verdict(*evidence):
    return json.dumps({"stage": "issue", "round": 1, "role": "verifier", "inputs_read": [], "findings": [],
                       "summary": "s", "checks": [{"name": e, "result": "pass", "evidence": e} for e in evidence]})


def manifest(root):
    rows = [line.split("\t") for line in (root / "MANIFEST.tsv").read_text().splitlines() if not line.startswith("#")]
    return {path: (int(size), sha, kind) for path, size, sha, kind in rows}


def test_files_in_a_round_subfolder_move_to_the_raw_folder_byte_for_byte(tmp_path):
    trace = b'{"method": "Input.dispatchMouseEvent"}\n' * 3
    root = issue(tmp_path, {"r1-verifier/repro/home/trace.jsonl": trace, "r1-verifier/unit.txt": "5 passed in 1.0s\n"})
    code, out = run("slim.py", root, raw=tmp_path / "raw")

    assert code == 0 and "moved 1 files" in out
    assert not (root / "r1-verifier" / "repro").exists()
    assert (tmp_path / "raw/issues/7-example/r1-verifier/repro/home/trace.jsonl").read_bytes() == trace
    assert manifest(root) == {"r1-verifier/repro/home/trace.jsonl":
                              (len(trace), hashlib.sha256(trace).hexdigest(), "moved")}
    assert (root / "r1-verifier" / "unit.txt").read_text() == "5 passed in 1.0s\n"


def test_a_long_log_keeps_the_lines_the_gates_read_and_the_full_file_goes_to_the_raw_folder(tmp_path):
    full = "\n".join(RUN) + "\n"
    root = issue(tmp_path, {"r1-verifier/integration.txt": full})
    run("slim.py", root, raw=tmp_path / "raw")
    kept = (root / "r1-verifier" / "integration.txt").read_text().splitlines()

    assert kept[0].startswith("[excerpt: ") and "issues/7-example/r1-verifier/integration.txt" in kept[0]
    assert hashlib.sha256(full.encode()).hexdigest() in kept[0]
    for line in (RUN[0], "PASS focus: click leaves the user's app in front — Terminal",
                 "FAIL wait: popup is adopted — timeout", "NOT-EXERCISED frontmost after open — screen locked",
                 "SUMMARY: 201 PASS, 1 FAIL"):
        assert line in kept
    assert "PASS check 50 — fine" not in kept and len(kept) < 40
    assert (tmp_path / "raw/issues/7-example/r1-verifier/integration.txt").read_text() == full
    assert manifest(root)["r1-verifier/integration.txt"][2] == "excerpt"


def test_a_pytest_count_in_the_middle_of_a_long_log_is_kept(tmp_path):
    lines = [f"line {i}" for i in range(80)]
    lines[40] = "1192 passed in 58.02s"
    root = issue(tmp_path, {"rebased-tests.txt": "\n".join(lines) + "\n"})
    run("slim.py", root, raw=tmp_path / "raw")

    assert "1192 passed in 58.02s" in (root / "rebased-tests.txt").read_text().splitlines()


def test_reports_verdicts_markdown_and_short_files_stay_as_they_are(tmp_path):
    files = {"REPORT.md": "# r\n" + "row\n" * 500, "design.md": "d\n" * 200, "gates.txt": "gate\n" * 80,
             "r1-coder/verdict.json": verdict("unit.txt"), "r1-coder/unit.txt": "3 passed in 0.1s\n",
             "r1-coder/shot.png": b"\x89PNG" + b"0" * 5000, "r1-coder/tests.diff": "+line\n" * 80,
             "r1-coder/earlier/verdict.json": verdict("x.txt"), "r1-coder/earlier/notes.md": "n\n"}
    root = issue(tmp_path, files)
    code, out = run("slim.py", root, raw=tmp_path / "raw")

    assert code == 0 and "moved 0 files, cut 0" in out
    assert {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} == set(files)
    assert not (tmp_path / "raw").exists()


def test_a_file_over_100_kb_in_a_round_folder_moves(tmp_path):
    root = issue(tmp_path, {"r1-coder/dump.json": b"x" * 100_001, "r1-coder/small.json": b"x" * 100_000})
    run("slim.py", root, raw=tmp_path / "raw")

    assert not (root / "r1-coder" / "dump.json").exists() and (root / "r1-coder" / "small.json").exists()
    assert (tmp_path / "raw/issues/7-example/r1-coder/dump.json").stat().st_size == 100_001


def test_check_exits_1_until_the_folder_is_slim_and_a_second_run_changes_nothing(tmp_path):
    root = issue(tmp_path, {"r1-verifier/integration.txt": "\n".join(RUN) + "\n", "r1-verifier/run/a.txt": "a\n"})
    code, out = run("slim.py", "--check", root, raw=tmp_path / "raw")
    assert code == 1 and "r1-verifier/integration.txt (cut)" in out and "r1-verifier/run/a.txt (move)" in out
    assert (root / "r1-verifier" / "run" / "a.txt").exists()

    run("slim.py", root, raw=tmp_path / "raw")
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert run("slim.py", "--check", root, raw=tmp_path / "raw") == (0, "")
    run("slim.py", root, raw=tmp_path / "raw")
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_a_log_written_again_after_slimming_keeps_both_raw_copies(tmp_path):
    first = "\n".join(RUN) + "\n"
    root = issue(tmp_path, {"r1-verifier/integration.txt": first})
    run("slim.py", root, raw=tmp_path / "raw")
    second = "\n".join(RUN[:-1] + ["SUMMARY: 202 PASS, 0 FAIL"]) + "\n"
    (root / "r1-verifier" / "integration.txt").write_text(second)
    run("slim.py", root, raw=tmp_path / "raw")
    raw = tmp_path / "raw/issues/7-example/r1-verifier"

    assert (raw / "integration.txt").read_text() == second
    assert (raw / f"integration.txt.{sha(first)[:12]}").read_text() == first
    assert manifest(root)["r1-verifier/integration.txt"][1] == sha(second)
    assert "SUMMARY: 202 PASS, 0 FAIL" in (root / "r1-verifier" / "integration.txt").read_text()


def test_two_worktrees_of_one_issue_keep_their_own_raw_file_and_both_verdicts_pass(tmp_path):
    files = {"r1-verifier/verdict.json": verdict("run/out.txt")}
    a = issue(tmp_path / "a", {**files, "r1-verifier/run/out.txt": "from a\n"})
    b = issue(tmp_path / "b", {**files, "r1-verifier/run/out.txt": "from b\n"})
    raw = tmp_path / "raw"
    run("slim.py", a, raw=raw)
    run("slim.py", b, raw=raw)

    assert sorted(p.read_text() for p in (raw / "issues/7-example/r1-verifier/run").iterdir()) == ["from a\n", "from b\n"]
    assert run("gate.py", a / "r1-verifier" / "verdict.json", raw=raw)[0] == 0
    assert run("gate.py", b / "r1-verifier" / "verdict.json", raw=raw)[0] == 0


def test_a_run_that_stops_halfway_can_be_run_again(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("slim_under_test", SCRIPTS / "slim.py")
    slim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(slim)
    monkeypatch.setenv("ABX_EVIDENCE_RAW", str(tmp_path / "raw"))
    root = issue(tmp_path, {"r1-verifier/verdict.json": verdict("a/out.txt", "b/out.txt"),
                            "r1-verifier/a/out.txt": "a\n", "r1-verifier/b/out.txt": "b\n"})
    move = shutil.move

    def stops_right_after_the_first_move(src, dst):
        move(src, dst)
        raise KeyboardInterrupt

    monkeypatch.setattr(slim.shutil, "move", stops_right_after_the_first_move)
    with pytest.raises(KeyboardInterrupt):
        slim.slim(root)
    assert run("gate.py", root / "r1-verifier" / "verdict.json", raw=tmp_path / "raw")[0] == 0

    run("slim.py", root, raw=tmp_path / "raw")
    assert run("slim.py", "--check", root, raw=tmp_path / "raw") == (0, "")
    assert run("gate.py", root / "r1-verifier" / "verdict.json", raw=tmp_path / "raw")[0] == 0


@pytest.mark.parametrize("folder", ["evidence", "evidence/issues", "evidence/issues/7-example/r1-coder"])
def test_any_folder_but_one_issue_folder_is_refused_and_nothing_moves(tmp_path, folder):
    root = issue(tmp_path, {"r1-coder/verdict.json": verdict("run/a.txt"), "r1-coder/run/a.txt": "a\n"})
    code, _ = run("slim.py", tmp_path / folder, raw=tmp_path / "raw")

    assert code == 2 and (root / "r1-coder" / "run" / "a.txt").exists() and not (tmp_path / "raw").exists()


def test_check_fails_while_the_slimmed_folder_is_not_committed(tmp_path):
    root = issue(tmp_path, {"r1-verifier/run/a.txt": "a\n", "r1-verifier/unit.txt": "1 passed in 0.1s\n"})
    git = ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "raw"], check=True)
    run("slim.py", root, raw=tmp_path / "raw")
    code, out = run("slim.py", "--check", root, raw=tmp_path / "raw")
    assert code == 1 and "not committed" in out and "MANIFEST.tsv" in out

    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "slim"], check=True)
    assert run("slim.py", "--check", root, raw=tmp_path / "raw") == (0, "")


def test_check_fails_when_a_listed_raw_file_is_gone(tmp_path):
    root = issue(tmp_path, {"r1-verifier/run/a.txt": "a\n"})
    run("slim.py", root, raw=tmp_path / "raw")
    (tmp_path / "raw/issues/7-example/r1-verifier/run/a.txt").unlink()
    code, out = run("slim.py", "--check", root, raw=tmp_path / "raw")

    assert code == 1 and "raw file missing or changed: r1-verifier/run/a.txt" in out


def test_gate_counts_a_moved_file_as_evidence_only_while_the_raw_file_is_there(tmp_path):
    root = issue(tmp_path, {"r1-verifier/verdict.json": verdict("repro/out.txt", "integration.txt"),
                            "r1-verifier/repro/out.txt": "ok\n",
                            "r1-verifier/integration.txt": "\n".join(RUN) + "\n"})
    raw = tmp_path / "raw"
    assert run("gate.py", root / "r1-verifier" / "verdict.json", raw=raw)[0] == 0
    run("slim.py", root, raw=raw)
    assert run("gate.py", root / "r1-verifier" / "verdict.json", raw=raw)[0] == 0

    (raw / "issues/7-example/r1-verifier/repro/out.txt").write_text("no\n")  # same size, other content
    code, out = run("gate.py", root / "r1-verifier" / "verdict.json", raw=raw)
    assert code == 2 and "missing or changed in the raw folder" in out

    (raw / "issues/7-example/r1-verifier/repro/out.txt").unlink()
    assert run("gate.py", root / "r1-verifier" / "verdict.json", raw=raw)[0] == 2


def test_gate_follows_a_verdict_that_cites_a_moved_file_in_another_round(tmp_path):
    root = issue(tmp_path, {"r1-review/verdict.json": verdict("../r1-verifier/run/out.txt"),
                            "r1-verifier/run/out.txt": "ok\n"})
    run("slim.py", root, raw=tmp_path / "raw")

    assert run("gate.py", root / "r1-review" / "verdict.json", raw=tmp_path / "raw")[0] == 0


def test_gate_still_rejects_a_file_that_never_existed(tmp_path):
    root = issue(tmp_path, {"r1-verifier/verdict.json": verdict("nothing.txt"), "r1-verifier/run/a.txt": "a\n"})
    run("slim.py", root, raw=tmp_path / "raw")
    code, out = run("gate.py", root / "r1-verifier" / "verdict.json", raw=tmp_path / "raw")

    assert code == 2 and "evidence file not found: 'nothing.txt'" in out
