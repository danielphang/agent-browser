"""r2 review: RV1 at unit level. A fake Chrome re-opens a dialog after every answer (while(!confirm()) under dismiss).
CDP.send has timeout=1 s; handlers pause 0.3 s each. Before the rvf1 fix wave, send raised TimeoutError after ~1 s.
Expected (bounded): TimeoutError within a few x the timeout. Observed is printed; outer guard kills it at 8 s."""
import asyncio, sys, time
sys.path.insert(0, "abx/tests")
from websockets.asyncio.server import serve
from abx import cdp
from test_dialog import BurstChrome

async def main():
    fake = BurstChrome(10**9)
    async with serve(fake.handler, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        c = await cdp.CDP.connect(f"ws://127.0.0.1:{port}/devtools/browser/fake", timeout=1)
        n = []
        async def on_dialog(p, sid):
            await asyncio.sleep(0.3)
            await c.post("Page.handleJavaScriptDialog", {"accept": False}, session_id=sid)
            n.append(1)
        c.handlers["Page.javascriptDialogOpening"] = on_dialog
        t = time.monotonic()
        try:
            await asyncio.wait_for(c.send("Input.dispatchMouseEvent", {"type": "mouseReleased"}, session_id="S1"), 8)
            print("returned")
        except TimeoutError as e:
            print(f"TimeoutError after {time.monotonic()-t:.2f}s, dialogs answered={len(n)}, "
                  f"raised_by={'outer 8s guard' if time.monotonic()-t >= 7.9 else 'CDP.send own timeout'}")
        finally:
            await c.close()
asyncio.run(main())
