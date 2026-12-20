"""r1 review: Submit application on the review page after Country Canada and `A friend` (the State and
`Tell us where` rows stay hidden). Fresh Chrome and server via r1-coder/run_check.py:

    ABX_IT_CDP_PORT=9356 ABX_IT_WEB_PORT=8896 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/362-wizard-journey/r1-coder/run_check.py <worktree> <this file>:canada"""
import re


def sent(t):
    return re.findall(r'"path": "(/wizard[^"]*)"', t.HDRLOG.read_text())


def canada(t):
    t.abx("open", f"{t.BASE}/wizard.html?tag=rcanada")
    s = t.abx("snapshot")
    t.abx("type", t.ref(s.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s.out, "textbox", "Email") or "e0", "ada@example.test")
    t.abx("select", t.ref(s.out, "combobox", "Country") or "e0", "Canada")
    s2 = t.abx("snapshot")
    t.abx("click", t.ref(s2.out, "button", "Next") or "e0")
    s3 = t.abx("snapshot")
    t.abx("click", t.ref(s3.out, "radio", "A friend") or "e0")
    t.abx("click", t.ref(s3.out, "checkbox", "I agree to the terms") or "e0")
    t.abx("click", t.ref(s3.out, "button", "Next") or "e0")
    review = t.abx("text")
    s4 = t.abx("snapshot")
    submit = t.abx("click", t.ref(s4.out, "button", "Submit application") or "e0")
    after = t.abx("text")
    for c in t.CMDS:
        print(f"$ abx {' '.join(c.argv)}  exit={c.code}", flush=True)
    print("--- review page text:", review.out.rstrip(), sep="\n", flush=True)
    print("--- page text after the Submit click:", after.out.rstrip(), sep="\n", flush=True)
    print(f"RESULT submit exit={submit.code}", flush=True)
    print(f"RESULT request log paths for /wizard*: {sent(t)}", flush=True)
