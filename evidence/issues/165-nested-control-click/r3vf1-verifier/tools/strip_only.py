"""Run only t_abx.py's check_strip (#182, ALL_CHECKS[137..141]) in a fresh throwaway Chrome, N times.

Usage (lane ports in ABX_IT_*):  uv run --project <checkout>/abx python <this> <checkout> <n>
Each round loads <checkout>/stealth-check/t_abx.py as a fresh module, keeps its main() (probe server, throwaway
profile and Chrome, cleanup) and swaps its run_checks for: abx open index.html, then check_strip(). Same check code,
same Chrome flags; the ~200 checks that run before it in a full t_abx.py run are skipped.
"""
import importlib.util, sys
checkout, n = sys.argv[1], int(sys.argv[2])
sys.path.insert(0, f"{checkout}/stealth-check")
fails = 0
for i in range(n):
    sys.argv = ["t_abx.py"]
    spec = importlib.util.spec_from_file_location(f"t_abx_strip_{i}", f"{checkout}/stealth-check/t_abx.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    def only_strip(m=m):
        m.abx("open", m.BASE + "/index.html?tag=it")
        m.check_strip()
        return 0
    m.run_checks = only_strip
    print(f"=== round {i + 1} of {n}, {checkout}", flush=True)
    m.main()
    fails += sum(r[0] == "FAIL" for r in m.RESULTS)
print(f"TOTAL FAIL lines: {fails}")
