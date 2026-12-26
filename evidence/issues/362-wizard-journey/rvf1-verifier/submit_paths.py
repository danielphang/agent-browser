"""rvf1 verifier, R1: Submit application on four journeys, then compare the GET that reaches the server with the
values the journey entered. Fresh Chrome and server via r1-coder/run_check.py:

    ABX_IT_CDP_PORT=9352 ABX_IT_WEB_PORT=8873 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/362-wizard-journey/r1-coder/run_check.py <worktree> <this file>:submit_paths

canada:      Canada, A friend (the reviewer's reproduction).
us-other:    United States + Texas, Other + "A podcast" (the one path that submitted before the fix).
stale-other: United States + New York, Other + "A podcast", then Search engine (Tell us where hidden, still holds text).
switched:    United States + California, then Canada, A friend (State hidden, still holds California).

Each line `CHECK <path> ok=<bool>` compares the logged query string, parsed, with the expected dict exactly."""
import re
from urllib.parse import parse_qsl, urlsplit

BASE_Q = {"fullname": "Ada Lovelace", "email": "ada@example.test", "updates": "No", "agree": "on"}
PATHS = {
    "canada": (["Country=Canada"], ["A friend"], {"country": "Canada", "heard": "A friend"}),
    "us-other": (["Country=United States", "State=Texas"], ["Other"],
                 {"country": "United States", "state": "Texas", "heard": "Other", "other": "A podcast"}),
    "stale-other": (["Country=United States", "State=New York"], ["Other", "Search engine"],
                    {"country": "United States", "state": "New York", "heard": "Search engine"}),
    "switched": (["Country=United States", "State=California", "Country=Canada"], ["A friend"],
                 {"country": "Canada", "heard": "A friend"}),
}


def sent(t):
    return re.findall(r'"path": "(/wizard[^"]*)"', t.HDRLOG.read_text())


def journey(t, tag):
    step1, radios, expect = PATHS[tag]
    t.abx("open", f"{t.BASE}/wizard.html?tag=v{tag}")
    s = t.abx("snapshot")
    t.abx("type", t.ref(s.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s.out, "textbox", "Email") or "e0", "ada@example.test")
    for pick in step1:
        field, value = pick.split("=")
        s = t.abx("snapshot")
        t.abx("select", t.ref(s.out, "combobox", field) or "e0", value)
    s = t.abx("snapshot")
    print(f"=== {tag}\n--- step 1 snapshot before Next:", s.out.rstrip(), sep="\n", flush=True)
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    for radio in radios:
        s = t.abx("snapshot")
        t.abx("click", t.ref(s.out, "radio", radio) or "e0")
        if radio == "Other":
            s = t.abx("snapshot")
            t.abx("type", t.ref(s.out, "textbox", "Tell us where") or "e0", "A podcast")
    s = t.abx("snapshot")
    print("--- step 2 snapshot before Next:", s.out.rstrip(), sep="\n", flush=True)
    t.abx("click", t.ref(s.out, "checkbox", "I agree to the terms") or "e0")
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    review = t.abx("text")
    s = t.abx("snapshot")
    before = sent(t)
    submit = t.abx("click", t.ref(s.out, "button", "Submit application") or "e0")
    after = t.abx("text")
    new = sent(t)[len(before):]
    got = [dict(parse_qsl(urlsplit(p).query)) for p in new if p.startswith("/wizard-done.html")]
    want = {**BASE_Q, **expect}
    print("--- review page text:", review.out.rstrip(), sep="\n", flush=True)
    print("--- page text after the Submit click:", after.out.rstrip(), sep="\n", flush=True)
    print(f"RESULT {tag} submit exit={submit.code}", flush=True)
    print(f"RESULT {tag} new /wizard* requests after Submit: {new}", flush=True)
    print(f"RESULT {tag} expected query: {want}", flush=True)
    print(f"CHECK {tag} ok={len(got) == 1 and got[0] == want}", flush=True)


def submit_paths(t):
    for tag in PATHS:
        journey(t, tag)
    print("--- every abx command:", flush=True)
    for c in t.CMDS:
        print(f"$ abx {' '.join(c.argv)}  exit={c.code}", flush=True)


def switched_only(t):
    """The switched journey alone in a fresh Chrome. In submit_paths its GET URL equals the canada journey's, so Chrome
    can answer it from its HTTP cache and the server logs nothing."""
    journey(t, "switched")
