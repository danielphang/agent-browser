# Issue #5 — CI workflow: unit tests on every PR

- **Goal**: every PR (and every push to main) gets a mechanical GitHub check that runs the abx unit suite
  (`cd abx && uv run pytest -q`) on a macOS runner, with uv installed by astral-sh/setup-uv.
- **Out of scope**: running the integration test in CI (it needs Chrome and an unlocked display, so it stays
  local — the README says so); any change to abx code or tests; branch protection settings.
- **Done when / proof**: `.github/workflows/test.yml` exists, the `test / unit` job runs on this PR and
  finishes green; the run URL, its conclusion and the job log are saved under `r1-coder/`. A local run of the
  same command is saved too, as a baseline.
- **Tier**: small (one new file plus a README line, trivially reversible). Docs/infra-only: no unit test is
  added — the workflow run on its own PR is the test. Actions are pinned to commit SHAs of releases that are
  at least two weeks old (supply-chain hygiene).
