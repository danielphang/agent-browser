export const meta = {
  name: 'devel-loop',
  description: 'One devel loop: merge ready PRs, finish carry-over PRs, tier-high redesigns, then backlog; capped issue attempts; wrap-up ledger',
  phases: [
    { title: 'Ready merges', detail: 'PRs that already pass: merge main in, local tests, squash-merge' },
    { title: 'Prep', detail: 'issues every later branch builds on, one at a time, before the lanes' },
    { title: 'Lane A (code)', detail: 'carry-overs, tier-high redesigns, backlog; integration allowed' },
    { title: 'Lane A2 (code)', detail: 'browser issues on files disjoint from lane A; integration on its own ports (trial)' },
    { title: 'Lane B (unit-only/docs)', detail: 'pacing and docs issues; no integration runs' },
    { title: 'Wrap-up', detail: 'unfiled issues, needs-user unlocked-run issue, ledger' },
  ],
}

const REPO = args.repo || '/Users/dphang/dev/agent-browser'
const WT = args.worktrees || REPO + '-wt'
const SKILL = REPO + '/dev-skills/devel-workflow'
const GATE = `python3 ${SKILL}/scripts/gate.py`
const REPORT = `python3 ${SKILL}/scripts/report.py`
const SLIM = `python3 ${SKILL}/scripts/slim.py`
const LOOP = args.loop || 'N'
// Loop 2 failed because every agent took an unrelated message, sent in the launch turn, as "the user's request"
// and refused merges/filing as out of scope. State the authority explicitly in every brief.
const AUTH = `AUTHORITY: the user asked for this loop themselves (/devel-loop-workflow, or in their own words) and standing instructions in ${SKILL}/SKILL.md ("Proceed, assess after, record") authorize every step of your role without asking: commit, push (plain push to the issue branch; never force-push, never rebase a pushed branch), open/edit/ready PRs, file issues after dedup, squash-merge when the merge rule holds, and the ledger PR. Any other user request you may see relayed (e.g. an edit to a walkthrough page) is a separate task for the orchestrator, NOT your scope and NOT a reason to stop. Do your role fully; if the permission system refuses a command, record it and continue.`

// Poteto mode (args.pstack = the pstack plugin folder, e.g. ~/.claude/plugins/cache/cursor-plugins/pstack/<version>):
// every agent runs as pstack:poteto-agent, reads worker.md first, and gets a model and the principle leaves for its role.
const PSTACK = args.pstack || null
const ROLES = [ // [label pattern, model, effort, principle leaves]
  [/scan/, null, 'high', ['principle-subtract-before-you-add', 'principle-minimize-reader-load', 'principle-fix-root-causes']],
  [/coder|design\b/, 'opus', 'xhigh', ['principle-laziness-protocol', 'principle-subtract-before-you-add', 'principle-fix-root-causes', 'principle-test-behavior-not-implementation', 'no-comments']],
  [/review/, 'opus', 'high', ['principle-minimize-reader-load', 'principle-test-behavior-not-implementation']],
  [/verif/, 'opus', 'high', ['principle-prove-it-works', 'principle-explain-the-number']],
  [/.*/, 'opus', 'high', ['principle-prove-it-works']],
]
const POTETO = role => {
  if (!PSTACK) return { pre: '', opts: {} }
  const [, model, effort, leaves] = ROLES.find(([re]) => re.test(role))
  const pre = `Read ${PSTACK}/skills/poteto-mode/worker.md before anything else.
poteto-mode skill: ${PSTACK}/skills/poteto-mode/SKILL.md. Principle leaves for your role (read each in full before applying it): ${leaves.map(l => `${PSTACK}/skills/${l}/SKILL.md`).join(', ')}.
This kickoff overrides worker.md in so many words on four points: (1) the bar is ${SKILL}/SKILL.md: its Severity definition decides what is blocking (including a new automation tell and an unruled test change, which are blocking even when no run fails), should-fix findings still get the fix waves this loop runs, and the verifier/reviewer/gatekeeper rounds ARE part of the bar; worker.md's "hold only for a failing run at this head or a bug a user would hit" applies only to anything that Severity definition does not classify; (2) a PR with a blocking finding left is turned back to draft by the gatekeeper; (3) evidence stays under evidence/issues/ as SKILL.md says; (4) if you are not a coder, apply the principle leaves as review lenses only: report in verdict.json, do not edit code and do not spawn agents. Everything else in worker.md applies: report problems main already has in one line, PR body at most 40 lines (Why / What changed / Scope / Tradeoffs / Blast Radius / Verification) linking REPORT.md in the evidence folder, PR title type(scope): subject.

`
  const playbook = /coder|design\b/.test(role) ? `Before coding, open the poteto-mode playbook that matches the issue (${PSTACK}/skills/poteto-mode/playbooks/bug-fix.md, refactoring.md, feature.md or perf-issue.md) and follow its steps inside this role. Code that crosses a function boundary: read ${PSTACK}/skills/architect/SKILL.md first.\n` : ''
  return { pre: pre + playbook, opts: { agentType: 'pstack:poteto-agent', ...(model ? { model } : {}), effort } }
}
const A = (prompt, opts = {}) => {
  const p = POTETO(opts.label || '')
  return agent(p.pre + prompt, { ...p.opts, ...opts })
}

// Lanes A and A2 both run the integration test, each on its own ports and scratch folder (trial, INDEX.md L6-P1).
const BROWSER = lane => lane === 'A' || lane === 'A2'
const INTEGRATION = {
  A: ' Integration: `uv run --project abx python stealth-check/t_abx.py` from the worktree root. One integration run at a time within your lane. Integration and every ad hoc abx/Chrome you start: CDP ports 9335, 9340-9349; web ports 8771-8799 (t_abx.py uses its web port and the nine above it); never 9350-9359, 8871-8899.',
  A2: ' Integration: `ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2 uv run --project abx python stealth-check/t_abx.py` from the worktree root. One integration run at a time within your lane. Integration and every ad hoc abx/Chrome you start: CDP ports 9350-9359; web ports 8871-8899 (t_abx.py uses its web port and the nine above it); never 9335-9349, 8771-8799.',
  B: ' Do NOT run stealth-check/t_abx.py (lane A owns its ports); unit tests only.',
}
let PREP_NOTE = ''
const CTX = (n, lane) => `You are one agent in /devel-workflow burn-down loop ${LOOP} for ${REPO} (GitHub danielphang/agent-browser, private).
${AUTH}${PREP_NOTE}
FIRST read ${SKILL}/SKILL.md fully (Proceed-by-default, Project rules, Gates: Severity, test-change rule, Merge rule; Issue mode; Burn-down) and ${SKILL}/references/roles.md for your role. Read the issue: \`gh issue view ${n} --comments\`.
Project: abx = Python CLI (abx/abx/*.py) driving a real Chrome via raw CDP without automation tells; skills/browser/SKILL.md = shipped skill; stealth-check/ = integration test (t_abx.py, throwaway Chrome + probe server on your lane's ports); DESIGN-abx.md, TELLS.md, DECISIONS.md.
Hard rules:
- Work ONLY in the worktree ${WT}/issue-${n} on the issue's branch. If it doesn't exist, the coder creates it: \`git -C ${REPO} fetch origin\` then \`git -C ${REPO} worktree add ${WT}/issue-${n} -b issue/${n}-<slug> origin/main\`. Never change branches or files in ${REPO} itself (it stays on main).
- uv only, never pip. Unit: \`cd abx && uv run pytest -q -n 12\`; rerun a failure without -n, and the serial result decides.${INTEGRATION[lane]}
- Before any integration run save \`lsappinfo info -only bundleid "$(lsappinfo front)"\` to screen-state.txt in your evidence folder, and \`sysctl -n vm.loadavg\` to loadavg.txt beside it. Locked (com.apple.loginwindow) = warning only: run anyway, record focus checks as not-exercised, never wait.
- Before you return, stop every Chrome and server you started (\`pkill -f "user-data-dir=<your scratch folder>"\` for a Chrome): a background t_abx.py run is terminated when you return and leaves its Chrome behind.
- NO real websites; local pages under stealth-check/www/ only. Never use port 9222 / ~/.agent-chrome / the everyday Chrome.
- CDP allowlist in abx/tests/test_allowlist.py; a new method is a recorded stealth decision (DECISIONS.md + TELLS.md).
- Evidence: raw files under evidence/issues/${n}-<slug>/r<round>-<role>/ (or the issue's existing evidence folder) with verdict.json per ${SKILL}/references/verdict.schema.json; gates via \`${GATE} <verdict.json>\`. Defect reproductions are finding evidence, NOT checks; checks = unit suite, integration run, tests-untouched diff, the issue's proof, the main-vs-branch regression run. A check that cannot run is not-exercised.
- Before every commit run \`${SLIM} <the issue's evidence folder>\` and commit everything it changed, MANIFEST.tsv included: it moves bulky raw files (round subfolders, files over 100 KB) to the raw folder outside git, cuts long logs to an excerpt, and prints where the full files are. Cite the same paths in verdict.json either way, quote the lines that prove a claim in REPORT.md, and never delete from the raw folder. A cited file missing from its round folder is at ${REPO}-evidence/<its path below evidence/>; the issue's MANIFEST.tsv lists it, and an excerpt's first line gives the full file's path.
- Prefer deletions; readable code; never weaken/skip/delete tests.
- Run gh commands as standalone shell calls (not after \`cd … &&\`). If a command is refused by the permission system, do not route around it: record the exact command in your output.
- Out-of-scope problems: put them in new_issues (title, body with evidence path, labels); only the gatekeeper files, except a tracker issue the PR must cite, which you file yourself after dedup (\`gh issue list --state all --limit 200\`).`

const ISSUES = { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, body: { type: 'string' }, labels: { type: 'array', items: { type: 'string' } } }, required: ['title', 'body'] } }
const CODER_SCHEMA = { type: 'object', properties: {
  status: { type: 'string', enum: ['done', 'blocked', 'needs-context'] }, branch: { type: 'string' }, worktree: { type: 'string' },
  pr_url: { type: 'string' }, evidence_dir: { type: 'string' }, summary: { type: 'string' }, new_issues: ISSUES,
  refused_commands: { type: 'array', items: { type: 'string' } } }, required: ['status', 'summary'] }
const VERDICT_SCHEMA = { type: 'object', properties: {
  gate: { type: 'string', enum: ['pass', 'pass-with-fixes', 'fail', 'invalid'] }, verdict_path: { type: 'string' },
  findings: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, severity: { type: 'string' }, claim: { type: 'string' }, evidence: { type: 'string' } }, required: ['severity', 'claim'] } },
  not_exercised: { type: 'array', items: { type: 'string' } }, summary: { type: 'string' }, new_issues: ISSUES,
  refused_commands: { type: 'array', items: { type: 'string' } } }, required: ['gate', 'summary', 'findings'] }
const GK_SCHEMA = { type: 'object', properties: {
  outcome: { type: 'string', enum: ['merged', 'merged-with-followup', 'merge-refused', 'left-open', 'abandoned', 'blocked'] },
  pr_url: { type: 'string' }, spot_check: { type: 'string' }, reason: { type: 'string' },
  focus_exercised: { type: 'boolean' }, touches_focus_or_launch: { type: 'boolean' },
  filed_issues: { type: 'array', items: { type: 'string' } }, unfiled_issues: ISSUES,
  refused_commands: { type: 'array', items: { type: 'string' } } }, required: ['outcome', 'reason'] }
const DESIGN_SCHEMA = { type: 'object', properties: { accepted: { type: 'boolean' }, note_path: { type: 'string' }, reason: { type: 'string' } }, required: ['accepted', 'reason'] }

const hasBlocking = v => (v?.findings || []).some(f => f.severity === 'blocking')
const actionable = v => (v?.findings || []).filter(f => f.severity === 'blocking' || f.severity === 'should-fix')

function gatekeeperPrompt(ctx, n, where, v, rv, newIssues, capped) {
  return `${ctx}

ROLE: gatekeeper (acting for the orchestrator), issue #${n}. ${where}
Last verifier gate: ${v ? v.gate : 'none'}; last reviewer gate: ${rv ? rv.gate : 'not run'}; loop cap reached: ${capped}.
1. Run ${GATE} on every verdict.json under the issue's evidence folder → gates.txt. Open at least one raw file each of the last verifier and reviewer verdicts cite and confirm it says what the verdict claims (spot_check).
2. Rule any unruled test change per the test-change rule (unruled at this point = blocking).
3. Write REPORT.md in the evidence folder: prose (what changed, proof, unproven/not-exercised, deferred items with the follow-up issue number, decisions made without the user) above the tables from \`${REPORT} <evidence folder>\`. Nits go under "Nits" in REPORT.md and into no issue. Use a shell redirect if the file tool refuses. Commit, push, and set the PR body to a summary of at most 40 lines (Why / What changed / Scope / Tradeoffs / Blast Radius / Verification) that links REPORT.md (\`gh pr edit <n> --body-file …\`, keep "Closes #${n}").
4. Apply the SKILL.md merge rule exactly. If it holds: \`git fetch origin\` then \`git merge origin/main\` in the worktree, each a standalone command (resolve conflicts keeping both intents; if non-trivial → left-open), full unit suite → rebased-tests.txt, \`${SLIM} <evidence folder>\`, commit, plain \`git push\` (never force); \`${SLIM} --check\` on every evidence/issues folder the PR changes must then exit 0 (it also fails on anything not committed), then (standalone) \`gh pr ready <n>\` if draft and \`gh pr merge <n> --squash --delete-branch\`. A should-fix that only REPORT.md or the PR body needs: fix it in step 3; it is then not open. If at the cap with a should-fix open, or a not-exercised item other than the focus checks a locked screen forces: FIRST file ONE follow-up issue ("Follow-up to #${n}: …", each such finding's id, claim, evidence path, suggested fix), cite it in REPORT.md under Deferred and in DECISIONS.md, then merge → outcome merged-with-followup. If gh pr merge is refused → outcome merge-refused, leave PR ready, comment on the issue. If a blocking finding or failed check remains → draft PR (\`gh pr ready <n> --undo\`), POSTMORTEM.md if at the cap, comment on the issue → left-open/abandoned.
   After a merge: \`git -C ${REPO} worktree remove ${WT}/issue-${n}\`, delete the local branch, and \`git -C ${REPO} pull --ff-only\` only if ${REPO} is on main with a clean tree.
5. File the proposed issues below after dedup (\`gh issue list --state all --limit 200\`), dropping any made stale by later rounds; return URLs in filed_issues and the full text of any you could not file in unfiled_issues.
6. Report focus_exercised (were the 3 focus integration checks actually exercised on the final code?) and touches_focus_or_launch (does the diff touch chrome.py launch/focus code or cli.py command flow around restore_front?).
Proposed issues:
${JSON.stringify(newIssues, null, 1)}`
}

async function verifyReview(ctx, n, lane, phaseName, where, startRound, maxRounds, newIssues) {
  let v = null
  let r = startRound
  const last = startRound + maxRounds - 1
  for (; r <= last; r++) {
    const narrow = r > 1
    v = await A(`${ctx}

ROLE: verifier, round ${r}, issue #${n}. ${where}
Do not trust the coder's report. Re-run the unit tests${BROWSER(lane) ? ' and the integration test if browser behaviour changed' : ''} yourself and save them. Produce the PROOF the issue's Done-when holds, end to end on local pages, raw output saved, and a main-vs-branch run of the same reproduction for regressions.
${narrow ? 'NARROWED ROUND: check only (a) the findings the last fix wave addressed (read the previous verifier/review verdicts in the evidence folder), (b) the regression run, (c) the fix wave\'s own diff. New should-fix discoveries go in new_issues; nits stay in verdict.json. Neither fails this round.' : 'Round 1: also hunt for paths the tests miss, new automation tells, and claims the raw files do not support.'}
Rule any removed/changed test line in DECISIONS.md (you, not the coder). Classify findings with the SKILL.md Severity definition.${BROWSER(lane) ? ' Save `sysctl -n vm.loadavg` beside screen-state.txt for each integration run. Repeat a FAIL that the diff does not explain 3 times, each with your lane integration command plus `--only check_<name>` for the check that failed; a check with an open flake issue gets the repeats too. 0 of 3 failing is a flake, not a finding: comment on the check\'s open flake issue with the lane and load average, or return a proposed issue `t_abx.py flake: <check>` in new_issues when it has none. Otherwise it is a finding.' : ''}
Write evidence/issues/${n}-*/r${r}-verifier/verdict.json, run ${GATE}, return its gate. Commit + push evidence only.`,
      { label: `#${n} verify r${r}`, phase: phaseName, schema: VERDICT_SCHEMA })
    if (!v) break
    newIssues.push(...(v.new_issues || []))
    if (v.gate === 'pass' || r === last) break
    if (!actionable(v).length && v.gate !== 'fail') break
    const fix = await A(`${ctx}

ROLE: coder, fix wave after verify r${r}, issue #${n}. ${where}
${r + 1 === last ? 'You are a FRESH coder for the final round: re-read code and findings without anchoring on earlier approaches. ' : ''}Findings (evidence under evidence/issues/${n}-*/r${r}-verifier/):
${JSON.stringify(actionable(v), null, 1)}
Reproduce each first; fix blocking then should-fix (prefer deletions). Save the unit run and each finding's reproduction on the fixed code (no full t_abx.py run: the verifier after you runs it) to rf${r}-coder/ with verdict.json; commit; push. If a finding is wrong, say so with evidence instead of changing code.`,
      { label: `#${n} coder fix r${r}`, phase: phaseName, schema: CODER_SCHEMA })
    if (fix) newIssues.push(...(fix.new_issues || []))
  }
  const capped = v && v.gate !== 'pass'
  let rv = null
  if (v && !hasBlocking(v)) {
    for (let k = 1; k <= 2; k++) {
      rv = await A(`${ctx}

ROLE: code reviewer, round ${k}, issue #${n}. ${where}
Review the whole PR diff (\`gh pr diff <n>\`, standalone; if GitHub refuses it as too large, \`git diff origin/main...HEAD\` in the worktree) against the issue: correctness, readability, deletions over additions, docs updated when behaviour changed, no unrecorded CDP method, evidence actually proves the Done-when (open the raw files). Report only what you can point at (file:line); unreproduced claims marked reproduced=false. Severity per SKILL.md.
Write evidence/issues/${n}-*/r${k}-review/verdict.json (use review2 folder name if r${k}-review exists from an earlier loop), run ${GATE}, return its gate. Commit + push evidence only.`,
        { label: `#${n} review r${k}`, phase: phaseName, schema: VERDICT_SCHEMA })
      if (!rv) break
      newIssues.push(...(rv.new_issues || []))
      const todo = actionable(rv)
      if (rv.gate === 'pass' || !todo.length || k === 2) break
      await A(`${ctx}

ROLE: coder, review fix wave ${k}, issue #${n}. ${where}
Fix these review findings (prefer deletions). Save the unit run and each finding's reproduction on the fixed code (no full t_abx.py run: the verifier after you runs it) to rvf${k}-coder/ with verdict.json, commit, push:
${JSON.stringify(todo, null, 1)}`,
        { label: `#${n} coder review-fix ${k}`, phase: phaseName, schema: CODER_SCHEMA })
      const re = await A(`${ctx}

ROLE: verifier, re-check after review fix wave ${k}, issue #${n}. ${where}
Check ONLY that these findings are fixed, plus a full regression run (unit${BROWSER(lane) ? ' + integration unless the fix wave changed only docs or evidence' : ''}). Save to evidence/issues/${n}-*/rvf${k}-verifier/ with verdict.json, run ${GATE}, return its gate. Commit + push evidence only.
${JSON.stringify(todo, null, 1)}`,
        { label: `#${n} re-verify ${k}`, phase: phaseName, schema: VERDICT_SCHEMA })
      if (re) { v = re; newIssues.push(...(re.new_issues || [])) }
    }
  }
  return { v, rv, capped: Boolean(capped || (rv && !hasBlocking(rv) && actionable(rv).length)) }
}

async function runIssue(item, lane, phaseName) {
  const n = item.n
  const ctx = CTX(n, lane)
  const newIssues = []
  log(`#${n}: starting (${item.kind}, lane ${lane})`)
  let where = ''

  if (item.kind === 'high') {
    const d = await A(`${ctx}

ROLE: designer (tier high), issue #${n}${item.related ? ` (also covers #${item.related.join(', #')})` : ''}. Its earlier attempt failed: PR ${item.pr} — read its POSTMORTEM.md / gates.txt / last verdicts in ${WT}/issue-${n}/evidence/issues/${n}-*/ (the worktree exists on branch ${item.branch}).
Write evidence/issues/${n}-*/design.md in that worktree: the approach, and a NEGATIVE-CASE MATRIX (every page class the earlier rounds failed on, plus main's behaviour on each, and what the new design does) — the design must never be worse than main on any row. Commit + push. Then return accepted=false (a reviewer decides) with note_path.`,
      { label: `#${n} design`, phase: phaseName, schema: DESIGN_SCHEMA })
    const dr = await A(`${ctx}

ROLE: design reviewer (fresh), issue #${n}. Read ${d?.note_path || `evidence/issues/${n}-*/design.md`} in ${WT}/issue-${n}, the earlier failures (gates.txt, POSTMORTEM.md, verifier verdicts) and the current code. Accept only if the negative-case matrix covers every failure seen so far and the design is no worse than main on every row, and it fits the module boundaries. Write your decision with reasons to design-review.md next to the note; commit + push. Return accepted + reason.`,
      { label: `#${n} design review`, phase: phaseName, schema: DESIGN_SCHEMA })
    if (!dr || !dr.accepted) {
      await A(`${ctx}

ROLE: gatekeeper, issue #${n}. The tier-high design was rejected: ${dr ? dr.reason : 'no review'}. Comment on issue #${n} with the reason and the design/design-review paths (standalone gh), add the label \`blocked\` via \`gh issue edit ${n} --add-label blocked\` (if refused, record it), leave PR ${item.pr} as draft. If an earlier gatekeeper comment on the issue says a design note was rejected before, also add the label \`needs-user\` and quote in your comment the question the reviewer wants the user to rule on. Return outcome=blocked.`,
        { label: `#${n} gatekeeper`, phase: phaseName, schema: GK_SCHEMA })
      log(`#${n}: design rejected → blocked`)
      return { n, outcome: 'blocked', reason: dr?.reason }
    }
    where = `Worktree ${WT}/issue-${n}, branch ${item.branch}, PR ${item.pr}. Approved design: ${d?.note_path || 'design.md'} (follow it).`
    const c = await A(`${ctx}

ROLE: coder (fresh), issue #${n}, implementing the approved design. ${where}
Merge origin/main into the branch first (git merge, never rebase). Add failing tests for every row of the negative-case matrix first (commit them alone, save red run), then implement. Save unit + integration runs to rH-coder/ with verdict.json, commit, push, update the PR.`,
      { label: `#${n} coder (design)`, phase: phaseName, schema: CODER_SCHEMA })
    if (c) newIssues.push(...(c.new_issues || []))
    const { v, rv, capped } = await verifyReview(ctx, n, lane, phaseName, where, 1, 2, newIssues)
    const gk = await A(gatekeeperPrompt(ctx, n, where, v, rv, newIssues, capped), { label: `#${n} gatekeeper`, phase: phaseName, schema: GK_SCHEMA })
    log(`#${n}: ${gk?.outcome}`)
    return { n, kind: item.kind, ...(gk || { outcome: 'unknown' }), verify: v?.gate, review: rv?.gate }
  }

  if (item.kind === 'verify') {
    // Code exists on the branch (an earlier loop's coder finished) but no verifier/reviewer ran: skip the coder.
    where = `Worktree ${WT}/issue-${n}, branch ${item.branch}, PR ${item.pr} (coded in an earlier loop, never verified; merge origin/main into the branch before testing; never rebase). ${item.hint || ''}`
    const { v, rv, capped } = await verifyReview(ctx, n, lane, phaseName, where, 1, 3, newIssues)
    const gk = await A(gatekeeperPrompt(ctx, n, where, v, rv, newIssues, capped), { label: `#${n} gatekeeper`, phase: phaseName, schema: GK_SCHEMA })
    log(`#${n}: ${gk?.outcome} PR ${item.pr}`)
    return { n, kind: item.kind, ...(gk || { outcome: 'unknown' }), pr_url: gk?.pr_url || `https://github.com/danielphang/agent-browser/pull/${item.pr}`, verify: v?.gate, review: rv?.gate }
  }

  if (item.kind === 'carry') {
    where = `Worktree ${WT}/issue-${n}, branch ${item.branch}, PR ${item.pr} (from an earlier loop).`
    const c = await A(`${ctx}

ROLE: coder (fresh), carry-over issue #${n}. ${where}
Read the PR's REPORT.md, gates.txt and the last verifier/reviewer verdicts in the evidence folder: they list the open findings. ${item.hint || ''}
Merge origin/main into the branch (git merge, never rebase; resolve conflicts keeping both intents), then fix the open blocking/should-fix findings (prefer deletions; add a unit test for each). Save unit${BROWSER(lane) ? ' + integration' : ''} runs to c2-coder/ with verdict.json, commit, push, mark the PR ready if it is a draft (\`gh pr ready <n>\`).`,
      { label: `#${n} coder (carry)`, phase: phaseName, schema: CODER_SCHEMA })
    if (c) newIssues.push(...(c.new_issues || []))
    const { v, rv, capped } = await verifyReview(ctx, n, lane, phaseName, where, 4, 2, newIssues)
    const gk = await A(gatekeeperPrompt(ctx, n, where, v, rv, newIssues, capped), { label: `#${n} gatekeeper`, phase: phaseName, schema: GK_SCHEMA })
    log(`#${n}: ${gk?.outcome}`)
    return { n, kind: item.kind, ...(gk || { outcome: 'unknown' }), verify: v?.gate, review: rv?.gate }
  }

  // new issue
  const coder = await A(`${ctx}

ROLE: coder, round 1, issue #${n}.
1. Create the worktree/branch. Write evidence/issues/${n}-<slug>/INTENT.md (goal, out of scope, done-when/proof, tier) in your own words.
2. Tests first: failing tests committed alone ("tests for #${n}"), red run saved to r1-coder/red.txt. Docs-only: skip tests; proof = the diff plus the check the issue names.
3. Implement. Save the unit run (and integration if browser behaviour changed, lanes A and A2 only) and \`git diff <tests-commit> -- abx/tests stealth-check/t_abx.py\` to r1-coder/. Update SKILL.md/README.md/TELLS.md/DECISIONS.md where behaviour or a decision changed.
4. r1-coder/verdict.json, commit, push, open the PR (standalone): \`gh pr create --title "<title> (#${n})" --body "Closes #${n} …"\`.
If it cannot be done here (needs the user, an external site, or a different design) → status=blocked with the reason, no PR, and (standalone gh) a comment on issue #${n} with the reason and the label \`needs-user\` (\`blocked\` when it needs a different design).`,
    { label: `#${n} coder r1`, phase: phaseName, schema: CODER_SCHEMA })
  if (!coder || coder.status !== 'done') {
    log(`#${n}: coder ${coder ? coder.status : 'died'}`)
    if (coder?.new_issues?.length) newIssues.push(...coder.new_issues)
    return { n, kind: item.kind, outcome: 'blocked', reason: coder ? coder.summary : 'coder died', unfiled_issues: newIssues }
  }
  newIssues.push(...(coder.new_issues || []))
  where = `Worktree ${coder.worktree || WT + '/issue-' + n}, branch ${coder.branch}, PR ${coder.pr_url}, evidence ${coder.evidence_dir}.`
  const { v, rv, capped } = await verifyReview(ctx, n, lane, phaseName, where, 1, 3, newIssues)
  const gk = await A(gatekeeperPrompt(ctx, n, where, v, rv, newIssues, capped), { label: `#${n} gatekeeper`, phase: phaseName, schema: GK_SCHEMA })
  log(`#${n}: ${gk?.outcome} ${gk?.pr_url || coder.pr_url || ''}`)
  return { n, kind: item.kind, ...(gk || { outcome: 'unknown' }), pr_url: gk?.pr_url || coder.pr_url, verify: v?.gate, review: rv?.gate }
}

// --- Ready merges (do not count against the cap)
const unlabelled = [...(args.prep || []), ...(args.laneA || []), ...(args.laneA2 || []), ...(args.laneB || [])].filter(i => !Array.isArray(i.labels)).map(i => i.n)
if (unlabelled.length) throw new Error(`lane items need labels copied from gh issue list --json number,labels: #${unlabelled.join(', #')}`)
phase('Ready merges')
const ready = []
for (const p of (args.ready || [])) {
  const r = await A(`${CTX(p.n, 'A')}

ROLE: gatekeeper for a PR that already passed every gate in loop 1 but whose merge was refused by permissions: PR #${p.pr} (issue #${p.n}), worktree ${WT}/issue-${p.n}, branch ${p.branch}.
Re-check its gates.txt (re-run ${GATE} on its verdicts), make sure REPORT.md exists in its evidence folder (build it with \`${REPORT} <evidence folder>\` plus a short prose header if missing; shell redirect if needed), run \`${SLIM} <evidence folder>\` and commit what it changed, and make sure the PR body is a summary of at most 40 lines linking it. \`git fetch origin\` then \`git merge origin/main\` (standalone commands), full unit suite → rebased-tests.txt, commit, plain \`git push\` (never force), then standalone \`gh pr merge ${p.pr} --squash --delete-branch\`. Then remove the worktree and local branch, and \`git -C ${REPO} pull --ff-only\` if ${REPO} is on main and clean. If anything fails or is refused, record it and leave the PR ready.`,
    { label: `ready #${p.pr}`, phase: 'Ready merges', schema: GK_SCHEMA })
  ready.push({ pr: p.pr, n: p.n, ...(r || { outcome: 'unknown' }) })
  log(`ready PR #${p.pr}: ${r?.outcome}`)
}

// --- Lanes with a shared cap of issue attempts
let attempts = 0
async function lane(items, laneId, phaseName) {
  const out = []
  for (const item of items) {
    const held = (item.labels || []).find(l => l === 'needs-user' || l === 'blocked')
    if (held) { log(`#${item.n}: skipped (label ${held})`); out.push({ n: item.n, outcome: 'skipped-label', reason: held }); continue }
    if (attempts >= args.cap) { log(`cap ${args.cap} reached; skipped #${item.n}`); out.push({ n: item.n, outcome: 'skipped-cap' }); continue }
    attempts++
    const r = await runIssue(item, laneId, phaseName)
    if (r.outcome === 'blocked' || r.outcome === 'merge-refused') attempts--
    out.push(r)
  }
  return out
}
const runLanes = (la, la2, lb) => parallel([
  () => lane(la, 'A', 'Lane A (code)'),
  () => lane(la2, 'A2', 'Lane A2 (code)'),
  () => lane(lb, 'B', 'Lane B (unit-only/docs)'),
])
// Prep: one at a time, merged before any lane starts (they count against the cap)
const prep = await lane(args.prep || [], 'A', 'Prep')
const prepOpen = prep.filter(p => !(p.outcome || '').startsWith('merged')).map(p => `#${p.n} (${p.outcome})`)
if (prepOpen.length) PREP_NOTE = `\nPrep items NOT merged this loop: ${prepOpen.join(', ')}. A hint that says one of them merged is wrong; check \`gh pr view\` and work from main as it is.`
let a = [], a2 = [], b = []
if (args.laneA || args.laneA2 || args.laneB) {
  const [ra, ra2, rb] = await runLanes(args.laneA || [], args.laneA2 || [], args.laneB || [])
  a.push(...ra); a2.push(...ra2); b.push(...rb)
}

// --- Scan mode (args.scan = [{unit, files, lane}]): scanners find defects, one filer turns them into issues,
// the lanes fix them, then rescan main until a round files nothing new or the cap is reached.
const SCAN_SCHEMA = { type: 'object', properties: { findings: { type: 'array', items: { type: 'object', properties: {
  title: { type: 'string' }, file: { type: 'string' }, line: { type: 'integer' }, kind: { type: 'string', enum: ['bug', 'subtraction', 'simplification', 'capability-gap', 'test-gap', 'doc-drift'] },
  evidence: { type: 'string' }, user_impact: { type: 'string' }, fix: { type: 'string' } }, required: ['title', 'file', 'kind', 'evidence', 'fix'] } } }, required: ['findings'] }
const FILED_SCHEMA = { type: 'object', properties: { filed: { type: 'array', items: { type: 'object', properties: {
  n: { type: 'integer' }, lane: { type: 'string', enum: ['A', 'A2', 'B'] }, title: { type: 'string' }, existing: { type: 'boolean' }, labels: { type: 'array', items: { type: 'string' } } }, required: ['n', 'lane'] } },
  dropped: { type: 'array', items: { type: 'string' } } }, required: ['filed'] }
const seenTitles = []
const worked = new Set([...(args.ready || []), ...(args.prep || []), ...(args.laneA || []), ...(args.laneA2 || []), ...(args.laneB || [])].map(i => i.n))
const scanFailures = []
for (let round = 1; args.scan && attempts < args.cap && round <= (args.scanRounds || 4); round++) {
  phase(`Scan ${round}`)
  log(`scan round ${round}: ${args.scan.length} units, ${args.cap - attempts} attempts left`)
  const found = await parallel(args.scan.flatMap(u => ['opus', 'fable'].map(model => () => A(`You are a codebase scanner for self-repair loop ${LOOP} in ${REPO} (GitHub danielphang/agent-browser). ${AUTH}
READ-ONLY: do not edit files, branches or GitHub. \`git -C ${REPO} pull --ff-only\` is the only write allowed, so you read current main.
Unit: ${u.unit}. Files: ${u.files.join(', ')} (read the callers and tests they touch too). Project rules: ${SKILL}/SKILL.md; abx design: DESIGN-abx.md, TELLS.md, DECISIONS.md; real usage: skills/browser/sites/*.md and ~/.abx/runs/*/actions.jsonl.
Find what would make abx better for an agent driving a real site, each provable on local pages: bugs (with a reproduction path), code to delete, simplifications that remove layers, capability gaps the skill or site notes show agents hitting, missing tests for behaviour users rely on, docs that no longer match the code. Every finding cites file:line and evidence you read. No style nits, no speculative guards. At most 6 findings, best first; zero is a fine answer.
Already filed or rejected (do not repeat): ${JSON.stringify(seenTitles.slice(-120))}`,
    { label: `scan r${round} ${u.unit} (${model})`, phase: `Scan ${round}`, schema: SCAN_SCHEMA, model }).then(r => r ? r.findings.map(f => ({ ...f, unit: u.unit, lane: u.lane })) : (scanFailures.push(`r${round} ${u.unit} ${model}`), [])))))
  if (scanFailures.length) log(`scanners that returned nothing so far: ${scanFailures.join(', ')}`)
  const findings = found.filter(Boolean).flat()
  if (!findings.length) { log(`scan round ${round}: nothing found; stopping`); break }
  const filed = await A(`You are the filer for self-repair loop ${LOOP} in ${REPO} (GitHub danielphang/agent-browser). ${AUTH}
Two independent scanners per unit produced these findings. Merge duplicates (two scanners agreeing raises confidence), check each against \`gh issue list --state all --limit 300 --json number,title,state,labels\` and \`gh pr list --state open --json number,headRefName\` (standalone): drop a finding covered by a CLOSED issue; for a finding covered by an OPEN issue, do not file a duplicate: if that issue is labelled needs-user or blocked, or has an open PR (branch issue/<n>-…), drop the finding, otherwise add the new evidence to it as one comment (\`gh issue comment\`) and return it in filed with existing=true. Also drop anything whose evidence you cannot confirm by reading the cited file:line, and style-only items. File each survivor as one GitHub issue (standalone \`gh issue create\`): title, body with the evidence, the user impact, the proposed fix and a "Done when" a verifier can prove on local pages, and the label \`self-repair\` (create the label first with \`gh label create self-repair\` if missing; if refused, file without it). Keep each issue to one PR's worth of work in one area. Lane: A if the fix touches browser behaviour (abx/abx/page.py, human.py, chrome.py, cdp.py, cli.py command flow) or stealth-check/t_abx.py, else B. Give lane A2 only to browser-behaviour issues whose files are disjoint from every lane A issue this round; when unsure, lane A. Order the list best value-for-cost first, at most ${args.cap - attempts} (new and existing together). Return each item's labels.
Findings: ${JSON.stringify(findings)}`,
    { label: `file r${round}`, phase: `Scan ${round}`, schema: FILED_SCHEMA })
  const items = (filed?.filed || []).filter(i => !worked.has(i.n)); items.forEach(i => worked.add(i.n))
  seenTitles.push(...findings.map(f => f.title))
  if (!items.length) { log(`scan round ${round}: nothing new to file; stopping`); break }
  log(`scan round ${round}: ${items.filter(i => !i.existing).length} filed, ${items.filter(i => i.existing).length} open issues reused`)
  const toItem = i => ({ n: i.n, kind: 'new', labels: i.labels || [] })
  const [ra, ra2, rb] = await runLanes(items.filter(i => i.lane === 'A').map(toItem), items.filter(i => i.lane === 'A2').map(toItem), items.filter(i => i.lane !== 'A' && i.lane !== 'A2').map(toItem))
  a.push(...ra); a2.push(...ra2); b.push(...rb)
}

// --- Wrap-up: unfiled issues, needs-user unlocked run, ledger rows
phase('Wrap-up')
const all = [...ready, ...prep, ...a, ...a2, ...b]
const unfiled = all.flatMap(x => x.unfiled_issues || [])
const noFocus = all.filter(x => (x.outcome || '').startsWith('merged') && x.focus_exercised === false).map(x => ({ n: x.n, pr: x.pr_url, touches: x.touches_focus_or_launch }))
const refused = all.flatMap(x => x.refused_commands || [])
const wrap = await A(`You are the orchestrator's wrap-up agent for burn-down loop ${LOOP} in ${REPO} (GitHub danielphang/agent-browser). Read ${SKILL}/SKILL.md.
${AUTH}
1. \`git -C ${REPO} pull --ff-only\` (main, clean tree) and run the unit suite there (\`cd ${REPO}/abx && uv run pytest -q -n 12\`; rerun a failure without -n, and the serial result decides), report the count.
2. File these unfiled issues after dedup (\`gh issue list --state all --limit 200\`), standalone gh calls: ${JSON.stringify(unfiled)}
3. If this list is non-empty, file ONE needs-user issue "Run t_abx.py unlocked on main <sha>" naming main's SHA and each PR merged without exercised focus checks, marking those that touch launch/focus code: ${JSON.stringify(noFocus)}
4. Append a "Burn-down loop ${LOOP}" section to ${REPO}/evidence/INDEX.md (one row per issue: issue, PR, outcome, the gatekeeper's spot-check in a few words, next) from these results, plus a "Refused commands" block if any: ${JSON.stringify(all.map(x => ({ n: x.n, kind: x.kind, outcome: x.outcome, pr: x.pr_url || x.pr, spot: (x.spot_check || '').slice(0, 200), reason: (x.reason || '').slice(0, 300) })))} Refused: ${JSON.stringify(refused)}
   Also record in that section: pstack folder ${PSTACK || 'none (plain agents)'}; scanners that returned nothing: ${JSON.stringify(scanFailures)}.
   Commit it on a branch \`ledger/loop${LOOP}\`, push, open a PR, and merge it (squash), all standalone gh calls.
5. Leftovers: \`lsof -nP -iTCP -sTCP:LISTEN\`, rows on ports 9335-9359, 8771-8799, 8871-8899. For each pid read \`ps -ww -o command= -p <pid>\`; stop it only when the command line holds a path under $TMPDIR or the session scratchpad (\`pkill -f "user-data-dir=<that profile>"\` for a Chrome, \`kill <pid>\` for a server). Leave anything else and report it.
Return a short summary: unit count on main, issues filed (URLs), the ledger PR URL, anything refused, processes stopped.`,
  { label: 'wrap-up', phase: 'Wrap-up' })

return { ready, prep, laneA: a, laneA2: a2, laneB: b, attempts, scanFailures, pstack: PSTACK, wrap }
