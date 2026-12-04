# #64 — stealth-check scripts default ABX_IT_BASE to one Claude session's scratchpad

- **Goal**: `stealth-check/t_abx.py` and `stealth-check/t_profiles.py` run for any user and any session without
  setting `ABX_IT_BASE`: the default scratch base becomes `Path(tempfile.gettempdir()) / "abx-it"` instead of a
  hard-coded `/private/tmp/claude-501/<session>/scratchpad/abx-it` path. `ABX_IT_BASE` still overrides it.
  `t_profiles.py` is listed next to `t_abx.py` in `README.md` and `DESIGN-abx.md`.
- **Out of scope**: what the scripts test, ports, the probe page, abx itself, any other evidence paths.
- **Done when / proof**: a new unit test (`abx/tests/test_it_scripts.py`) that reads both scripts' source and asserts
  the `ABX_IT_BASE` default is `tempfile.gettempdir()`-based (no absolute string literal, no session path) and that
  the README and DESIGN list `t_profiles.py` — red before, green after; full unit suite green; each script's
  `SCRATCH` assignment evaluated with `ABX_IT_BASE` unset resolves under the temp dir on the branch and to the
  session path on main, and `ABX_IT_BASE` still overrides it. No browser behaviour changes, so `t_abx.py` is not
  a required check here (and this lane is not lane A).
- **Tier**: small (two script constants + docs; no abx code, no CDP).
