"""r1 verifier probes of wizard.html, run through the coder's harness (fresh Chrome and server per invocation):

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8872 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/362-wizard-journey/r1-coder/run_check.py <worktree> <this file>:<func>

journey: the issue's Done-when, one fresh load, printed raw (review list, State/Tell us where presence, request log).
paths: paths check_wizard does not take (Enter on a step, a stale Next ref on the review page, a corrected email,
a country changed back, Other changed to another choice, an empty step)."""
import re


def sent(t):
    return re.findall(r'"path": "(/wizard[^"]*)"', t.HDRLOG.read_text())


def show(label, r):
    print(f"--- {label}: $ abx {' '.join(r.argv)} exit={r.code}", flush=True)
    if r.out.strip():
        print(r.out.rstrip(), flush=True)
    if r.err.strip():
        print("stderr:", r.err.rstrip(), flush=True)


def heading(out):
    return next((line.strip() for line in out.splitlines() if "- heading" in line), None)


def fill_step1(t, tag, email="ada@example.test"):
    t.abx("open", f"{t.BASE}/wizard.html?tag={tag}")
    s = t.abx("snapshot")
    t.abx("type", t.ref(s.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s.out, "textbox", "Email") or "e0", email)
    t.abx("select", t.ref(s.out, "combobox", "Country") or "e0", "United States")
    s2 = t.abx("snapshot")
    t.abx("select", t.ref(s2.out, "combobox", "State") or "e0", "California")
    return s2


def journey(t):
    o = t.abx("open", f"{t.BASE}/wizard.html?tag=vjourney")
    s1 = t.abx("snapshot")
    show("step 1 snapshot before any choice", s1)
    t.abx("type", t.ref(s1.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s1.out, "textbox", "Email") or "e0", "ada@example.test")
    c = t.abx("select", t.ref(s1.out, "combobox", "Country") or "e0", "United States")
    s2 = t.abx("snapshot")
    show("step 1 snapshot after select United States", s2)
    t.abx("select", t.ref(s2.out, "combobox", "State") or "e0", "California")
    n1 = t.abx("click", t.ref(s2.out, "button", "Next") or "e0")
    s3 = t.abx("snapshot")
    show("step 2 snapshot before Other", s3)
    t.abx("click", t.ref(s3.out, "radio", "Other") or "e0")
    s4 = t.abx("snapshot")
    show("step 2 snapshot after Other", s4)
    t.abx("type", t.ref(s4.out, "textbox", "Tell us where") or "e0", "A podcast")
    t.abx("click", t.ref(s4.out, "switch", "Email me updates") or "e0")
    t.abx("click", t.ref(s4.out, "checkbox", "I agree to the terms") or "e0")
    n2 = t.abx("click", t.ref(s4.out, "button", "Next") or "e0")
    txt = t.abx("text")
    show("review step text", txt)
    exits = [x.code for x in t.CMDS]
    print(f"RESULT exits={exits}", flush=True)
    print(f"RESULT State in snapshot before/after United States: "
          f"{[t.ref(x.out, 'combobox', 'State') is not None for x in (s1, s2)]}", flush=True)
    print(f"RESULT Tell us where in snapshot before/after Other: "
          f"{[t.ref(x.out, 'textbox', 'Tell us where') is not None for x in (s3, s4)]}", flush=True)
    print(f"RESULT request log paths for /wizard*: {sent(t)}", flush=True)


def paths(t):
    # 1. Enter in a step-1 field with step 1 complete: does the form submit or advance?
    s = fill_step1(t, "venter1")
    e = t.abx("press", "Enter")
    a = t.abx("snapshot")
    print(f"PATH1 Enter on step 1 (State focused): exit={e.code} heading after={heading(a.out)} log={sent(t)}",
          flush=True)

    # 2. Enter in `Tell us where` with step 2 complete: does it skip the review step and submit?
    s = fill_step1(t, "venter2")
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    s3 = t.abx("snapshot")
    t.abx("click", t.ref(s3.out, "radio", "Other") or "e0")
    s4 = t.abx("snapshot")
    t.abx("click", t.ref(s4.out, "checkbox", "I agree to the terms") or "e0")
    w = t.abx("type", t.ref(s4.out, "textbox", "Tell us where") or "e0", "A podcast")
    before = sent(t)
    e = t.abx("press", "Enter")
    a = t.abx("snapshot")
    show("PATH2 snapshot after Enter in Tell us where", a)
    print(f"PATH2 Enter in Tell us where, step 2 complete: exit={e.code} heading after={heading(a.out)} "
          f"log before={before} log after={sent(t)}", flush=True)

    # 3. A stale Next ref clicked again once the review step shows: refused, or does it reach another element?
    s = fill_step1(t, "vstale")
    t.abx("click", t.ref(s.out, "button", "Next") or "e0")
    s3 = t.abx("snapshot")
    t.abx("click", t.ref(s3.out, "radio", "A friend") or "e0")
    t.abx("click", t.ref(s3.out, "checkbox", "I agree to the terms") or "e0")
    nxt = t.ref(s3.out, "button", "Next") or "e0"
    n2 = t.abx("click", nxt)
    before = sent(t)
    again = t.abx("click", nxt)
    show("PATH3 second click on the Next ref after the review step shows", again)
    a = t.abx("snapshot")
    print(f"PATH3 stale Next ref {nxt}: first exit={n2.code} second exit={again.code} heading after={heading(a.out)} "
          f"log before={before} log after={sent(t)}", flush=True)

    # 4. Taken email, Tab, then corrected with --clear: does Next go through?
    t.abx("open", f"{t.BASE}/wizard.html?tag=vfix")
    s = t.abx("snapshot")
    t.abx("type", t.ref(s.out, "textbox", "Full name") or "e0", "Ada Lovelace")
    t.abx("type", t.ref(s.out, "textbox", "Email") or "e0", "taken@example.test")
    t.abx("press", "Tab")
    err = t.abx("snapshot")
    t.abx("select", t.ref(err.out, "combobox", "Country") or "e0", "Canada")
    fx = t.abx("type", t.ref(err.out, "textbox", "Email") or "e0", "ada@example.test", "--clear")
    n = t.abx("click", t.ref(err.out, "button", "Next") or "e0")
    a = t.abx("snapshot")
    show("PATH4 snapshot after correcting the email and Next", a)
    print(f"PATH4 corrected email: error listed before fix={'already registered' in err.out} type exit={fx.code} "
          f"Next exit={n.code} heading after={heading(a.out)}", flush=True)

    # 5. Country back to Canada after State chosen: State leaves the snapshot and the review.
    s = fill_step1(t, "vcountry")
    t.abx("select", t.ref(s.out, "combobox", "Country") or "e0", "Canada")
    c = t.abx("snapshot")
    print(f"PATH5 State listed after Country back to Canada: {t.ref(c.out, 'combobox', 'State') is not None}",
          flush=True)
    t.abx("click", t.ref(c.out, "button", "Next") or "e0")
    s3 = t.abx("snapshot")
    # 6. Other, then A friend: Tell us where leaves; review says A friend.
    t.abx("click", t.ref(s3.out, "radio", "Other") or "e0")
    t.abx("click", t.ref(s3.out, "radio", "A friend") or "e0")
    s4 = t.abx("snapshot")
    print(f"PATH6 Tell us where listed after Other then A friend: "
          f"{t.ref(s4.out, 'textbox', 'Tell us where') is not None}", flush=True)
    # 7. Next on step 2 with the required box unticked: refused with a message.
    n = t.abx("click", t.ref(s4.out, "button", "Next") or "e0")
    r = t.abx("snapshot")
    show("PATH7 snapshot after Next with I agree unticked", r)
    t.abx("click", t.ref(r.out, "checkbox", "I agree to the terms") or "e0")
    t.abx("click", t.ref(r.out, "button", "Next") or "e0")
    txt = t.abx("text")
    show("PATH5/6 review text", txt)
    print(f"PATH log at end={sent(t)}", flush=True)
