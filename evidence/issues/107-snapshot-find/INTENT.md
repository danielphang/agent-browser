# #107 — snapshot --find <text>

**Goal.** `abx snapshot --find <text>` prints only the outline lines whose role or name contains `<text>`
(case-insensitive), each with its kept ancestor lines for context and the header line, with refs exactly as in the
full outline. The snapshot state is still saved, so the printed refs are valid for `click`/`type`. An agent can find
"Close modal" on a long page in a few lines instead of raising `--max` to 60000 (~15k tokens per call).

**Out of scope.** `text <eN>` (subtree text) — mentioned in the issue as optional; left out to keep this a pure
format change. No CDP change, no change to the default outline. The #3 reorder heuristic stays abandoned.

**Done when / proof.**
- Unit tests in `abx/tests/test_snapshot.py`: a match keeps its ancestors (indentation unchanged) and drops unrelated
  lines; matching is case-insensitive on role and on name; refs and `-> url` identical to the full outline; no match
  prints a clear note; `--find` combines with `--all` and `--max`; a match deep in a big page (past the 12000 cap) is
  found without raising `--max`.
- CLI test: `abx snapshot --find X` parses and `cmd_snapshot` passes the filter through while still saving the
  snapshot state.
- Full unit suite green; tests-untouched diff after the tests commit.
- Docs: `skills/browser/SKILL.md`, `README.md` command table, and the baylandsgolflinks site note use `--find`.

**Tier.** small (one pure function + one argparse flag, easy to undo).
