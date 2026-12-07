"""R168-1 reproduction: the harness's focus instrument is now abx's own chrome.frontmost(). If it loses the pid (as
`lsappinfo info -only bundleid` does, test_focus.py GHOSTTY fixture), abx stops restoring the front AND every sample the
harness takes has front pid None, so every gating focus check PASSes while the test Chrome sits in front."""
import importlib.util, sys, tempfile, os
from pathlib import Path
from unittest import mock

H = Path(sys.argv[1])
sys.argv = [str(H)]
os.environ["ABX_IT_BASE"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("h", H); t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
TEST_CHROME = 222
t.PRE_FRONT.update(pid=111, bundle="com.mitchellh.ghostty")  # unlocked, Ghostty in front before launch
blind = lambda: (None, "com.google.Chrome")  # what a pid-less parse gives while the test Chrome is frontmost
with mock.patch.object(t.chrome, "frontmost", blind):
    t.CMDS.extend([t.R(("open", "x"), 0, "ok\n", "", 0.0, 1.0),
                   t.R(("click", "e19"), 0, "ok\nnew tab: x\n", "", 10.0, 12.5),
                   t.R(("snapshot",), 0, "ok\n", "", 12.6, 13.0)])
    # the monitor's own sampling, with the test Chrome really in front from t=10 on (never restored)
    t.SAMPLES.extend((i / 10, t.chrome.frontmost()[0], TEST_CHROME) for i in range(200))
    t.check_focus(1.0)
for st, name, detail, _ in t.RESULTS:
    print(st, name, "--", detail)
print("gating FAILs:", sum(st == "FAIL" for st, *_ in t.RESULTS))
