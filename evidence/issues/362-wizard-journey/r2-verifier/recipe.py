"""r2 verifier: follow the SKILL.md Forms in steps pattern word for word on wizard.html (fresh Chrome and server).

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8872 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/362-wizard-journey/r1-coder/run_check.py <worktree> <this file>:recipe

The pattern: snapshot after each select or click on a choice; after type, press Tab then snapshot; click Next to go
to the next step (never press Enter); read the review page with text and stop there."""
import re


def sent(t):
    return re.findall(r'"path": "(/wizard[^"]*)"', t.HDRLOG.read_text())


def recipe(t):
    t.abx("open", f"{t.BASE}/wizard.html?tag=v2recipe")
    s = t.abx("snapshot")
    t.abx("type", t.ref(s.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s.out, "textbox", "Email") or "e0", "ada@example.test")
    t.abx("press", "Tab")
    t.abx("snapshot")
    t.abx("select", t.ref(s.out, "combobox", "Country") or "e0", "United States")
    s2 = t.abx("snapshot")
    t.abx("select", t.ref(s2.out, "combobox", "State") or "e0", "California")
    t.abx("snapshot")
    t.abx("click", t.ref(s2.out, "button", "Next") or "e0")
    s3 = t.abx("snapshot")
    t.abx("click", t.ref(s3.out, "radio", "Other") or "e0")
    s4 = t.abx("snapshot")
    t.abx("type", t.ref(s4.out, "textbox", "Tell us where") or "e0", "A podcast")
    t.abx("press", "Tab")
    t.abx("snapshot")
    t.abx("click", t.ref(s4.out, "switch", "Email me updates") or "e0")
    t.abx("snapshot")
    t.abx("click", t.ref(s4.out, "checkbox", "I agree to the terms") or "e0")
    t.abx("snapshot")
    t.abx("click", t.ref(s4.out, "button", "Next") or "e0")
    txt = t.abx("text")
    for c in t.CMDS:
        print(f"$ abx {' '.join(c.argv)}  exit={c.code}", flush=True)
    print("--- review page text:", txt.out.rstrip(), sep="\n", flush=True)
    print(f"RESULT exits={[c.code for c in t.CMDS]}", flush=True)
    print(f"RESULT request log paths for /wizard*: {sent(t)}", flush=True)
