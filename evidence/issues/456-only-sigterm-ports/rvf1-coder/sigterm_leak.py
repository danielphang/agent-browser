"""#456 rvf1: the SIGTERM disposition that main() leaves in the process that called it, as the in-process unit tests
call it. usage (ABX_IT_* set to free ports): sigterm_leak.py <harness>"""
import importlib.util, signal, sys
harness = sys.argv[1]
sys.argv = [harness, "--only", "check_wait_popup"]
spec = importlib.util.spec_from_file_location("t_abx", harness)
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
t.chrome.frontmost = lambda: (None, None)
t.check_wait_popup = lambda: t.check("fake: check_wait_popup", True)
print("before main:", signal.getsignal(signal.SIGTERM))
print("main returned", t.main())
print("after main:", signal.getsignal(signal.SIGTERM))
