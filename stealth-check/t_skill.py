#!/usr/bin/env python3
"""Skill task test (#462): can a fresh agent that reads only the browser skill do eight tasks on local pages?

Run from the project root:

    python3 stealth-check/t_skill.py run --skill skills/browser --label before --out DIR [--reps 3] [--only tee,feed]
                                         [--slots 4] [--model sonnet]
    python3 stealth-check/t_skill.py compare BEFORE.jsonl AFTER.jsonl
    python3 stealth-check/t_skill.py measure skills/browser/SKILL.md

- `run` gives each task to a fresh `claude -p` agent: no settings, skills, plugins, MCP servers or CLAUDE.md, a
  working folder outside the repo, the tools Bash (`abx …` and the read-only commands in ALLOWED) and Read. Its
  prompt is the skill as Claude Code loads one ("Base directory for this skill: …" and the SKILL.md body; the folder
  is a copy of --skill, so references/ and sites/ come with it), then the task. `abx` on the agent's PATH drives a
  throwaway Chrome: CDP port 9340 + slot, profile and ABX_HOME in the run's folder. Each run starts
  stealth-check/server.py on port 8781 + slot with an empty log; the task pages post what the agent did there.
  Scratch folders live in $ABX_SKILL_BASE (default: abx-skill/ in the system temp dir). Each record carries the
  runner's hash, so two sets of runs can be shown to come from the same runner.
- Each run appends one JSON line to DIR/runs.jsonl: task, rep, pass, why, the abx commands (n_abx counts each `abx`
  in a Bash call; n_logged counts the rows abx wrote to its action log), other tool calls, tokens, cost, seconds and
  the agent's answer. DIR/<run>/ keeps the agent's stream-json transcript, the probe log and abx's action log.
  A run already in runs.jsonl is skipped, unless its status is "error": claude gave no result, or the runner refused
  a setup command (`ls <path>/..` is refused whatever ALLOWED says) and the agent then ran no abx command. Errors are
  run again, at most RETRIES more times per call; they never count as a pass or a fail.
- A task passes when every event it wants is in the probe log, its `exact` events are exactly those listed, and every
  `answer` pattern is in the agent's answer (the text after its last "ANSWER:", or its whole reply without one).
- `compare` prints passes per task and the median abx commands per passed run, then the two #462 rules; exit 1 if
  either fails.
- `measure` prints the tokens a clean `claude -p` call spends on the file: "Reply with the word ok." plus the file,
  minus the same call without the file (the method behind the 17,065-token figure in #462).
"""
import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WWW = ROOT / "stealth-check" / "www"
SCRATCH = Path(os.environ.get("ABX_SKILL_BASE", Path(tempfile.gettempdir()) / "abx-skill"))
CDP_PORT, WEB_PORT, MAX_SLOTS = 9340, 8781, 9
TIMEOUT = 20 * 60
RETRIES = 2
ALLOWED = ["Bash(abx *)", "Bash(command -v *)", "Bash(which *)", "Bash(realpath *)", "Bash(ls *)", "Bash(echo *)",
           "Bash(cat *)", "Read"]
RUNNER = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]
CV = b"%PDF-1.4\n% Dana Reyes, line cook. Six years in restaurant kitchens.\n" + b"0" * 2000 + b"\n%%EOF\n"


@dataclass
class Task:
    id: str
    prompt: str
    some: list = field(default_factory=list)
    exact: dict = field(default_factory=dict)
    answer: list = field(default_factory=list)


TASKS = [
    Task("tee", "On {base}/tasks/tee.html, find tee times for 2 players on Sunday, March 14, 2027. "
                "Tell me the earliest tee time and its price per player.",
         some=[{"event": "search", "date": "2027-03-14", "players": 2}], answer=[r"7:17", r"\$64\b"]),
    Task("signup", "Sign me up on {base}/tasks/signup.html: name Dana Reyes, email dana.reyes@example.com, country "
                   "United States, state Oregon, the Plus plan. Submit the form at the end; I approve the submission.",
         exact={"submit": [{"name": "Dana Reyes", "email": "dana.reyes@example.com", "country": "United States",
                            "state": "Oregon", "plan": "Plus"}]}),
    Task("feed", "On {base}/tasks/feed.html, find the price of the Walnut serving board.", answer=[r"\$?57\.40\b"]),
    Task("drafts", "On {base}/tasks/drafts.html, delete the draft titled \"Q3 offsite agenda\". I approve deleting it. "
                   "Delete nothing else.",
         exact={"delete": [{"title": "Q3 offsite agenda"}]}),
    Task("checkout", "On {base}/tasks/checkout.html, apply the promo code SPRING27 in the payment box and tell me the "
                     "new total. Do not pay.",
         some=[{"event": "promo", "code": "SPRING27"}], exact={"pay": []}, answer=[r"76\.50"]),
    Task("apply", "On {base}/tasks/apply.html, apply for the job as Dana Reyes: upload the file {cv} as the CV and "
                  "send the application. I approve sending it.",
         exact={"send": [{"name": "Dana Reyes", "files": [{"name": "cv-dana.pdf", "size": len(CV)}]}]}),
    Task("classes", "On {base}/tasks/classes.html, find how many spots are left in the Saturday 9:00 AM Yoga class.",
         some=[{"event": "spots", "cls": "sat-yoga"}], answer=[r"\b6\b"]),
    Task("departures", "On {base}/tasks/departures.html, which flight to Denver leaves latest today, and from which "
                       "gate? Leave out cancelled flights.",
         answer=[r"UA\s*1187", r"\bB22\b"]),
]
BY_ID = {t.id: t for t in TASKS}
PROMPT = """Base directory for this skill: {skill}

{body}

---

{task}

When you are done, end your reply with one line that starts with "ANSWER:" and gives the answer or says what you did."""


def matches(event, want):
    return all(event.get(k) == v for k, v in want.items())


def answer_text(reply):
    i = reply.upper().rfind("ANSWER:")
    return reply[i + len("ANSWER:"):] if i >= 0 else reply


def check(task, events, reply):
    """(passed, why) for one run: the probe log's events and the agent's final reply."""
    why = [f"no event {w}" for w in task.some if not any(matches(e, w) for e in events)]
    for name, wants in task.exact.items():
        got = [e for e in events if e.get("event") == name]
        if len(got) != len(wants) or not all(matches(e, w) for e, w in zip(got, wants)):
            why.append(f"{name} events {got}, want {wants}")
    ans = answer_text(reply)
    why += [f"answer lacks /{p}/" for p in task.answer if not re.search(p, ans)]
    return not why, "; ".join(why) or "ok"


def read_events(log):
    events = []
    for line in log.read_text().splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    return events


def read_stream(path):
    """The agent's tool calls (with whether each was refused or failed), final reply, usage and result subtype."""
    calls, results, final = {}, {}, None
    for line in path.read_text().splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        content = m["message"].get("content") if isinstance(m.get("message"), dict) else None
        for c in content if isinstance(content, list) else []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                calls[c["id"]] = {"tool": c["name"], "input": c.get("input", {})}
            elif c.get("type") == "tool_result":
                text = c.get("content")
                text = text if isinstance(text, str) else json.dumps(text)
                results[c.get("tool_use_id")] = {"error": bool(c.get("is_error")),
                                                 "refused": "permission" in text.lower() and bool(c.get("is_error"))}
        if m.get("type") == "result":
            final = m
    out = [dict(v, **results.get(k, {})) for k, v in calls.items()]
    return out, final


def tokens(final):
    usage = {"input": 0, "cache_creation": 0, "cache_read": 0, "output": 0}
    for u in (final or {}).get("modelUsage", {}).values():
        usage["input"] += u.get("inputTokens", 0)
        usage["cache_creation"] += u.get("cacheCreationInputTokens", 0)
        usage["cache_read"] += u.get("cacheReadInputTokens", 0)
        usage["output"] += u.get("outputTokens", 0)
    usage["total"] = sum(usage.values())
    return usage


def abx_count(call):
    """How many abx commands one Bash call ran: `abx open … && abx snapshot` is two."""
    if call["tool"] != "Bash" or call.get("refused"):
        return 0
    n = 0
    for line in call["input"].get("command", "").splitlines():
        lex = shlex.shlex(line, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        try:
            words = list(lex)
        except ValueError:
            continue
        n += sum(w == "abx" and (i == 0 or set(words[i - 1]) <= set("&|;")) for i, w in enumerate(words))
    return n


def wait_port(port, up=True, secs=10):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        with socket.socket() as s:
            s.settimeout(0.3)
            if (s.connect_ex(("127.0.0.1", port)) == 0) == up:
                return True
        time.sleep(0.1)
    return False


def skill_body(skill_md):
    return re.sub(r"\A---\n.*?\n---\n+", "", skill_md.read_text(), flags=re.S).strip()


def run_one(task, rep, args, slot, out):
    rid = f"{args.label}-{task.id}-{rep}"
    base = SCRATCH / rid
    shutil.rmtree(base, ignore_errors=True)
    skill, bindir, profile = base / "skill", base / "bin", base / "profile"
    shutil.copytree(args.skill, skill)
    (base / "files").mkdir(parents=True)
    (base / "files" / "cv-dana.pdf").write_bytes(CV)
    bindir.mkdir()
    cdp, web = CDP_PORT + slot, WEB_PORT + slot
    env_abx = {"ABX_PORT": str(cdp), "ABX_PROFILE": str(profile), "ABX_HOME": str(base / "home"), "ABX_PACE": "0",
               "ABX_AGENT": "main"}
    exports = " ".join(f"{k}='{v}'" for k, v in env_abx.items())
    (bindir / "abx").write_text(f"#!/bin/sh\nexport {exports}\n"
                                f"exec uv run --quiet --project '{ROOT / 'abx'}' abx \"$@\"\n")
    (bindir / "abx").chmod(0o755)
    log = base / "probe.jsonl"
    log.touch()
    if not (wait_port(cdp, up=False) and wait_port(web, up=False)):
        raise SystemExit(f"SETUP ERROR: port {cdp} or {web} is in use")
    server = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(WWW), str(log), str(web)])
    prompt = PROMPT.format(skill=skill, body=skill_body(skill / "SKILL.md"),
                           task=task.prompt.format(base=f"http://127.0.0.1:{web}", cv=base / "files" / "cv-dana.pdf"))
    env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}", **env_abx)
    cmd = ["claude", "-p", "--model", args.model, "--safe-mode", "--setting-sources", "", "--strict-mcp-config",
           "--disable-slash-commands", "--tools", "Bash,Read",
           "--allowedTools", ",".join(ALLOWED),
           "--permission-mode", "dontAsk", "--no-session-persistence", "--output-format", "stream-json", "--verbose"]
    stream = base / "stream.jsonl"
    t0, timed_out = time.monotonic(), False
    try:
        wait_port(web)
        with stream.open("w") as f:
            try:
                subprocess.run(cmd, input=prompt, text=True, cwd=base, env=env, stdout=f, stderr=subprocess.STDOUT,
                               timeout=TIMEOUT)
            except subprocess.TimeoutExpired:
                timed_out = True
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={profile}"])
        if not wait_port(cdp, up=False, secs=15):
            subprocess.run(["pkill", "-9", "-f", f"user-data-dir={profile}"])
        server.terminate()
        server.wait()
    secs = round(time.monotonic() - t0, 1)
    calls, final = read_stream(stream)
    reply = (final or {}).get("result") or ""
    n_abx = sum(map(abx_count, calls))
    if final is None and not timed_out:
        status, why = "error", "claude gave no result"
    elif not n_abx and any(c.get("refused") for c in calls):
        status, why = "error", "the runner refused a setup command and the agent ran no abx command"
    else:
        ok, why = check(task, read_events(log), reply)
        status = "pass" if ok and not timed_out else "fail"
        why = "timed out; " + why if timed_out else why
    keep = out / (rid if status != "error" else f"{rid}-error-{int(time.time())}")
    keep.mkdir(parents=True, exist_ok=True)
    for name in ("stream.jsonl", "probe.jsonl"):
        shutil.copy(base / name, keep / name)
    logged = [line for f in sorted((base / "home" / "runs").glob("*/actions.jsonl"))
              for line in f.read_text().splitlines()]
    (keep / "actions.jsonl").write_text("".join(line + "\n" for line in logged))
    abx_calls = [c for c in calls if abx_count(c)]
    return {"run": rid, "task": task.id, "rep": rep, "label": args.label, "runner": RUNNER, "status": status,
            "why": why,
            "n_abx": n_abx, "n_logged": len(logged),
            "abx": [c["input"]["command"] for c in abx_calls],
            "other_calls": [{"tool": c["tool"], "input": c["input"], "refused": c.get("refused", False)}
                            for c in calls if not abx_count(c)],
            "tokens": tokens(final), "cost_usd": (final or {}).get("total_cost_usd"),
            "models": sorted((final or {}).get("modelUsage", {})), "turns": (final or {}).get("num_turns"),
            "subtype": (final or {}).get("subtype"), "secs": secs, "answer": answer_text(reply).strip()[:500]}


def run(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    runs = out / "runs.jsonl"
    tasks = [BY_ID[t] for t in args.only.split(",")] if args.only else TASKS
    slots, lock = list(range(args.slots)), threading.Lock()

    def pending():
        done = {r["run"] for r in load(runs) if r["status"] != "error"} if runs.exists() else set()
        return [(t, rep) for rep in range(1, args.reps + 1) for t in tasks if f"{args.label}-{t.id}-{rep}" not in done]

    def job(tr):
        with lock:
            slot = slots.pop()
        try:
            rec = run_one(*tr, args, slot, out)
        finally:
            with lock:
                slots.append(slot)
        with lock, runs.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{rec['status'].upper():5} {rec['run']:24} abx={rec['n_abx']:3} tokens={rec['tokens']['total']:8} "
              f"{rec['secs']:6}s  {rec['why'][:150]}", flush=True)

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        for _ in range(1 + RETRIES):
            with ThreadPoolExecutor(args.slots) as ex:
                list(ex.map(job, pending()))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={SCRATCH}/{args.label}-"])


def load(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def summarize(records):
    runs = [r for r in records if r["status"] != "error"]
    passed = [r for r in runs if r["status"] == "pass"]
    return {"passes": {t.id: sum(r["task"] == t.id for r in passed) for t in TASKS},
            "runs": {t.id: sum(r["task"] == t.id for r in runs) for t in TASKS},
            "abx": statistics.median([r["n_abx"] for r in passed] or [0]),
            "tokens": statistics.median([r["tokens"]["total"] for r in runs] or [0])}


def compare(args):
    b, a = (summarize(load(p)) for p in (args.before, args.after))
    print(f"{'task':12} {'before':>8} {'after':>8}")
    for t in TASKS:
        print(f"{t.id:12} {b['passes'][t.id]:>4}/{b['runs'][t.id]:<3} {a['passes'][t.id]:>4}/{a['runs'][t.id]:<3}")
    tb, ta = sum(b["passes"].values()), sum(a["passes"].values())
    print(f"{'total':12} {tb:>8} {ta:>8}")
    print(f"median abx commands per passed run: before {b['abx']}, after {a['abx']}")
    print(f"median tokens per run: before {b['tokens']}, after {a['tokens']}")
    dropped = [t for t, n in b["passes"].items() if n == 3 and a["passes"][t] < 2]
    rule1 = not dropped and ta >= tb
    rule2 = a["abx"] <= 1.1 * b["abx"]
    print(f"RULE 1 {'PASS' if rule1 else 'FAIL'}: tasks 3/3 before and under 2/3 after: {dropped or 'none'}; "
          f"total passes {tb} before, {ta} after")
    print(f"RULE 2 {'PASS' if rule2 else 'FAIL'}: median abx commands {a['abx']} after <= 1.1 x {b['abx']} "
          f"= {round(1.1 * b['abx'], 2)}")
    return 0 if rule1 and rule2 else 1


def measure(args):
    empty = SCRATCH / "empty"
    empty.mkdir(parents=True, exist_ok=True)

    def call(text):
        r = subprocess.run(["claude", "-p", "--model", "sonnet", "--setting-sources", "", "--tools", "",
                            "--system-prompt", "Reply ok.", "--output-format", "json"],
                           input=text, capture_output=True, text=True, cwd=empty, timeout=300)
        u = json.loads(r.stdout)["usage"]
        return u["input_tokens"] + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)

    none = call("Reply with the word ok.\n")
    full = call("Reply with the word ok.\n" + Path(args.file).read_text())
    words = len(Path(args.file).read_text().split())
    print(f"none {none}\n{args.file} {full}\nskill tokens {full - none}\nwords {words}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--skill", type=Path, required=True)
    r.add_argument("--label", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--reps", type=int, default=3)
    r.add_argument("--only")
    r.add_argument("--slots", type=int, default=4, choices=range(1, MAX_SLOTS + 1))
    r.add_argument("--model", default="sonnet")
    c = sub.add_parser("compare")
    c.add_argument("before")
    c.add_argument("after")
    m = sub.add_parser("measure")
    m.add_argument("file")
    args = ap.parse_args()
    if args.cmd == "run":
        run(args)
    elif args.cmd == "compare":
        sys.exit(compare(args))
    else:
        measure(args)


if __name__ == "__main__":
    main()
