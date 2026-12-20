"""#165 c2 coder: run stealth-check/t_abx.py's harness (server, throwaway Chrome, probe log) with only check_card_c2,
to try the two new checks before a full run. Run from the worktree root with the ABX_IT_* ports of the lane."""
import importlib.util
import sys

sys.argv = ["t_abx.py"]
spec = importlib.util.spec_from_file_location("t_abx", "stealth-check/t_abx.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
t.run_checks = lambda: (t.check_card_c2(), 0)[1]
rc = t.main()
print([r for r in t.RESULTS])
sys.exit(rc)
