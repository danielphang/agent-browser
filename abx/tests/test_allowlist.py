"""Static CDP allowlist over abx/abx/*.py. DESIGN-abx.md v2.1 "CDP allowlist"; TELLS B1, B7, C11, C5."""
import re
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "abx"

ALLOW = {
    "Target.getTargets", "Target.createTarget", "Target.attachToTarget",
    "Accessibility.getFullAXTree", "DOM.getContentQuads", "DOM.getNodeForLocation", "DOM.resolveNode", "Page.createIsolatedWorld",
    "Page.navigate", "Page.getNavigationHistory", "Page.navigateToHistoryEntry", "Page.captureScreenshot",
    "Page.getLayoutMetrics", "Runtime.callFunctionOn", "Runtime.evaluate", "Input.dispatchMouseEvent",
    "Input.dispatchKeyEvent", "Emulation.setFocusEmulationEnabled",
    "Page.close",  # #106: `back` closes an adopted tab with no previous page, beforeunload first (DECISIONS.md)
    "Page.enable", "Page.handleJavaScriptDialog",  # #11 JS dialogs (DECISIONS.md, TELLS.md B12)
    "Page.javascriptDialogOpening",  # #11: an event abx listens for (the scan cannot tell events from methods)
    # #8 upload: a trusted click opens the chooser, intercepted (Page.enable delivers the event); DECISIONS.md D-8
    "Page.disable", "Page.setInterceptFileChooserDialog", "DOM.setFileInputFiles",
    "Page.fileChooserOpened",  # the event abx waits for (the scan sees event names too)
}
ALLOW |= {"DOM.describeNode"}  # #9: an <iframe> element's frameId (read-only, not page-visible; DECISIONS.md, TELLS B13)

# All CDP domains (tip-of-tree protocol). A token `<Domain>.<lowercaseMethod>` is a CDP method reference.
DOMAINS = """Accessibility Animation Audits Autofill BackgroundService BluetoothEmulation Browser CSS CacheStorage Cast
Console DOM DOMDebugger DOMSnapshot DOMStorage Database Debugger DeviceAccess DeviceOrientation Emulation
EventBreakpoints Extensions FedCm Fetch FileSystem HeadlessExperimental HeapProfiler IO IndexedDB Input Inspector
LayerTree Log Media Memory Network Overlay PWA Page Performance PerformanceTimeline Preload Profiler Runtime Schema
Security ServiceWorker Storage SystemInfo Target Tethering Tracing WebAudio WebAuthn""".split()

TOKEN = re.compile(r"(?<![\w.])(" + "|".join(sorted(DOMAINS, key=len, reverse=True)) + r")\.([a-z][A-Za-z]*)\b")

NEVER = ["Runtime.enable", "Console.enable", "Log.enable", "Network.enable", "Fetch.enable",
         "DOM.scrollIntoViewIfNeeded", "Input.insertText", "Input.synthesizeScrollGesture",
         "Page.addScriptToEvaluateOnNewDocument", "Runtime.addBinding", "Target.activateTarget", "Page.bringToFront",
         "Target.closeTarget"]  # #106 V106-1: closes a tab without its beforeunload, unlike a person's close


def sources():
    files = sorted(PKG.glob("*.py"))
    return {f.name: f.read_text() for f in files}


def methods_used():
    used = {}
    for name, src in sources().items():
        for m in TOKEN.finditer(src):
            used.setdefault(f"{m.group(1)}.{m.group(2)}", set()).add(name)
    return used


def test_every_cdp_method_is_allowlisted():
    used = methods_used()
    bad = {m: sorted(f) for m, f in used.items() if m not in ALLOW}
    assert not bad, f"CDP methods outside the DESIGN allowlist: {bad}"


def test_forbidden_methods_absent():
    for name, src in sources().items():
        for m in NEVER:
            assert m not in src, f"{m} in {name}"
        assert not re.search(r"['\"](Runtime|Console|Log|Network|Fetch)\.['\"]?\s*\+", src), \
            f"dynamically built method name in {name}"


def test_scan_is_not_vacuous():
    """The scan must see the core methods abx needs; an empty package (or one hiding method names) fails."""
    used = methods_used()
    for m in ["Accessibility.getFullAXTree", "Input.dispatchMouseEvent", "Input.dispatchKeyEvent",
              "Target.createTarget", "Target.attachToTarget", "Emulation.setFocusEmulationEnabled",
              "DOM.getContentQuads", "Page.captureScreenshot", "Page.navigate"]:
        assert m in used, f"{m} not found in abx/abx/*.py"


def test_create_target_only_in_helper():
    used = methods_used()
    assert used.get("Target.createTarget") == {"chrome.py"}
    src = sources()["chrome.py"]
    assert src.count("Target.createTarget") == 1, "createTarget only via create_agent_target (focus:false)"


def test_page_domain_enabled_only_for_upload():
    """#8: Page.enable (needed for Page.fileChooserOpened) is scoped to the upload command and undone there."""
    src = sources()
    assert methods_used().get("Page.enable") == {"cli.py"} and src["cli.py"].count("Page.enable") == 1
    body = src["cli.py"].split("async def cmd_upload", 1)[1].split("\n    async def ", 1)[0]
    for m in ["Page.enable", "Page.disable", "Page.setInterceptFileChooserDialog", "DOM.setFileInputFiles"]:
        assert m in body, f"{m} outside cmd_upload"
