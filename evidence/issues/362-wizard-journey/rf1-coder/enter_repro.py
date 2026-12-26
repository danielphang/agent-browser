"""rf1 coder reproduction of V1: Enter in a field of a complete step 2 of wizard.html sends the form.

    ABX_IT_CDP_PORT=9352 ABX_IT_WEB_PORT=8882 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/362-wizard-journey/r1-coder/run_check.py <worktree> <this file>:enter_on_step2"""
import re


def sent(t):
    return re.findall(r'"path": "(/wizard[^"]*)"', t.HDRLOG.read_text())


def enter_on_step2(t):
    t.abx("open", f"{t.BASE}/wizard.html?tag=rf1enter")
    s1 = t.abx("snapshot")
    t.abx("type", t.ref(s1.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s1.out, "textbox", "Email") or "e0", "ada@example.test")
    t.abx("select", t.ref(s1.out, "combobox", "Country") or "e0", "United States")
    s2 = t.abx("snapshot")
    t.abx("select", t.ref(s2.out, "combobox", "State") or "e0", "California")
    t.abx("click", t.ref(s2.out, "button", "Next") or "e0")
    s3 = t.abx("snapshot")
    t.abx("click", t.ref(s3.out, "radio", "Other") or "e0")
    s4 = t.abx("snapshot")
    t.abx("click", t.ref(s4.out, "checkbox", "I agree to the terms") or "e0")
    t.abx("type", t.ref(s4.out, "textbox", "Tell us where") or "e0", "A podcast")
    before = sent(t)
    e = t.abx("press", "Enter")
    after = t.abx("snapshot")
    print("--- snapshot before Enter (step 2):", s4.out.rstrip(), sep="\n", flush=True)
    print("--- $ abx press Enter", f"exit={e.code}", e.out.rstrip(), sep="\n", flush=True)
    print("--- snapshot after Enter:", after.out.rstrip(), sep="\n", flush=True)
    print(f"RESULT exits={[x.code for x in t.CMDS]}", flush=True)
    print(f"RESULT /wizard* requests before Enter: {before}", flush=True)
    print(f"RESULT /wizard* requests after Enter: {sent(t)}", flush=True)
