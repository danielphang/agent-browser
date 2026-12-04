# Issue #5: CI runs the unit tests on every PR

Closes #5

## What changed
- New `.github/workflows/test.yml` (18 lines). On every `pull_request` and every push to `main` it runs one job, `test / unit`, on `macos-latest`. The job checks out the repo, installs uv with `astral-sh/setup-uv` and runs `uv run pytest -q` in `abx/`. Both actions are pinned to full commit SHAs, and the token is `contents: read` only.
- `README.md`: 3 lines saying CI runs the unit tests and the integration test (`stealth-check/t_abx.py`) stays local, because it needs a real Chrome and an unlocked display.
- No abx code, tests, CDP methods or stealth docs changed.

## Proof
All paths are relative to `evidence/issues/5-ci-unit-tests/`.

| check | result | evidence file |
|---|---|---|
| Workflow `test / unit` ran on its own PR and passed (run [47292293216](https://github.com/danielphang/agent-browser/actions/runs/47292293216), head c961f71); `gh pr checks 25` = pass | pass | r1-review/ci-head.txt |
| Earlier heads were green too (runs 47292026058, 47291612563) | pass | r1-verifier/ci-runs.txt |
| The CI log shows the job really ran `uv run pytest -q` and got 109 passed (lines 168-182) | pass | r1-verifier/ci-log-head.txt |
| Negative control: one failing test makes the CI step's exact command and shell exit 1, so the check would go red | pass | r1-verifier/negative-control.txt |
| Action pins are full SHAs that match their tags; both releases are at least 2 weeks old | pass | r1-verifier/action-pins.txt |
| Tests are untouched: nothing changed under abx/tests, abx/abx or stealth-check/t_abx.py | pass | r1-verifier/test-diff.txt |
| The lockfile matches pyproject (`uv lock --check` exits 0) | pass | r1-review/lock-check.txt |
| Local unit suite: 109 passed (run separately by the coder, verifier and reviewer) | pass | r1-coder/unit.txt, r1-verifier/unit.txt, r1-review/unit.txt |
| Unit suite on the rebased branch: 109 passed (already up to date with origin/main 730a96a) | pass | rebased-tests.txt |
| Gate output for every verdict: coder, verifier and reviewer all pass | pass | gates.txt |

## Unproven / not-exercised
- **Integration test `stealth-check/t_abx.py`:** not run. The brief forbids it because another lane uses its ports, and no browser code changed.
- **Browser behaviour on local pages:** does not apply. The change is CI config and a README edit only.
- **actionlint static check:** not run because actionlint is not installed (r1-review/actionlint.txt). GitHub parsed and ran the workflow successfully, which r1-review/ci-head.txt shows.
- **Push-to-main trigger:** not yet seen firing. It is first exercised by the merge of this PR.

## Deferred should-fix / nits
These are nits only. No should-fix or blocking findings were raised.
- V1 / R1: `uv run pytest -q` without `--locked` would silently re-lock a stale `abx/uv.lock`. Suggested fix: `uv run --locked pytest -q`. `--locked` already passes (r1-review/lock-check.txt).
- V2: the uv and Python versions are not pinned. CI got uv 0.13.12 and CPython 3.15.2; local uses 3.13 (r1-verifier/ci-log-head.txt).
- R2: `actions/checkout` leaves `persist-credentials: true` on. The token is read-only, so the impact is minimal. Suggested fix: `persist-credentials: false`.
- R3: put the run URL in the PR body. Done in this report.

## Decisions made without the user
- The runner is `macos-latest`, not Linux, to match the real target platform.
- No new unit test was added. The workflow running on its own PR is the test, and a negative control backs it up.
- The three nits above were left unfixed so the merged change stays the reviewed one. They are cheap to apply later.
- The PR was merged under the burn-down merge rule: all gates passed, the suite is green on the rebased branch, and the user reviews merged PRs at the end and can revert.

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
