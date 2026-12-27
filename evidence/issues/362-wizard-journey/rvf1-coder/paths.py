"""rvf1 coder, R1: Submit application on three paths where a revealed row ends up hidden. Fresh Chrome and server
via r1-coder/run_check.py:

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8872 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/362-wizard-journey/r1-coder/run_check.py <worktree> <this file>:paths

canada: Canada, A friend. State and Tell us where stay hidden.
us-friend: United States and California, A friend. Tell us where stays hidden.
switched: United States and California, then Canada, Other and A podcast. State is hidden again, holding California."""
import re

STEP1 = {"canada": ["Canada"], "us-friend": ["United States", "California"], "switched": ["United States", "California",
                                                                                         "Canada"]}
HEARD = {"canada": "A friend", "us-friend": "A friend", "switched": "Other"}


def sent(t):
    return re.findall(r'"path": "(/wizard[^"]*)"', t.HDRLOG.read_text())


def journey(t, tag):
    t.abx("open", f"{t.BASE}/wizard.html?tag={tag}")
    s = t.abx("snapshot")
    t.abx("type", t.ref(s.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s.out, "textbox", "Email") or "e0", "ada@example.test")
    for choice in STEP1[tag]:
        s = t.abx("snapshot")
        field = "State" if choice == "California" else "Country"
        t.abx("select", t.ref(s.out, "combobox", field) or "e0", choice)
    s = t.abx("snapshot")
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    s = t.abx("snapshot")
    t.abx("click", t.ref(s.out, "radio", HEARD[tag]) or "e0")
    if HEARD[tag] == "Other":
        s = t.abx("snapshot")
        t.abx("type", t.ref(s.out, "textbox", "Tell us where") or "e0", "A podcast")
    t.abx("click", t.ref(s.out, "checkbox", "I agree to the terms") or "e0")
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    review = t.abx("text")
    s = t.abx("snapshot")
    before = sent(t)
    submit = t.abx("click", t.ref(s.out, "button", "Submit application") or "e0")
    after = t.abx("text")
    print(f"=== {tag}", flush=True)
    print("--- review page text:", review.out.rstrip(), sep="\n", flush=True)
    print(f"RESULT {tag} submit exit={submit.code}", flush=True)
    print("--- page text after the Submit click:", after.out.rstrip(), sep="\n", flush=True)
    print(f"RESULT {tag} new /wizard* requests after Submit: {sent(t)[len(before):]}", flush=True)


def paths(t):
    for tag in STEP1:
        journey(t, tag)
    print("--- every abx command:", flush=True)
    for c in t.CMDS:
        print(f"$ abx {' '.join(c.argv)}  exit={c.code}", flush=True)


def next_refuses(t):
    """Next with United States and no State stays on step 1; Next with Other and an empty Tell us where stays on step 2."""
    t.abx("open", f"{t.BASE}/wizard.html?tag=refuse")
    s = t.abx("snapshot")
    t.abx("type", t.ref(s.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s.out, "textbox", "Email") or "e0", "ada@example.test")
    t.abx("select", t.ref(s.out, "combobox", "Country") or "e0", "United States")
    s = t.abx("snapshot")
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    step1 = t.abx("text")
    print("--- after Next with United States and no State:", step1.out.rstrip(), sep="\n", flush=True)
    t.abx("select", t.ref(s.out, "combobox", "State") or "e0", "California")
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    s = t.abx("snapshot")
    t.abx("click", t.ref(s.out, "radio", "Other") or "e0")
    t.abx("click", t.ref(s.out, "checkbox", "I agree to the terms") or "e0")
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    step2 = t.abx("text")
    print("--- after Next with Other and an empty Tell us where:", step2.out.rstrip(), sep="\n", flush=True)
    print(f"RESULT step 1 held: {'Step 1 of 3' in step1.out and 'Complete this step to continue' in step1.out}",
          flush=True)
    print(f"RESULT step 2 held: {'Step 2 of 3' in step2.out and 'Complete this step to continue' in step2.out}",
          flush=True)
    print(f"RESULT /wizard* requests: {sent(t)}", flush=True)
    print("--- every abx command:", flush=True)
    for c in t.CMDS:
        print(f"$ abx {' '.join(c.argv)}  exit={c.code}", flush=True)
