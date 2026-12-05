"""R1-1 reproduction (reviewer): CDP.event() puts its timeout around the event handlers it runs, unlike CDP.send(),
which only times the wait for Chrome. A JS dialog that opens while `upload` waits for the chooser gets its handler
(cli.Run.on_dialog: a 0.7-4.3 s human pause, then Page.handleJavaScriptDialog) cancelled mid-pause when the wait's
timeout (3 s in cmd_upload) ends first, so the dialog is never answered.
Fake websocket: one Page.javascriptDialogOpening event, then silence. Handler: sleep 1.0 s then record 'answered'.
event() timeout: 0.5 s. Compare with send() under the same handler and a 0.5 s timeout."""
import asyncio, json, sys
sys.path.insert(0, "abx")
from abx.cdp import CDP

DIALOG = {"method": "Page.javascriptDialogOpening", "sessionId": "S", "params": {"type": "alert", "message": "x"}}

class WS:
    def __init__(self, answer_after_event=False):
        self.q = asyncio.Queue(); self.q.put_nowait(json.dumps(DIALOG)); self.answer = answer_after_event
    async def recv(self):
        return await self.q.get()
    async def send(self, m):
        mid = json.loads(m)["id"]
        if self.answer:
            async def later():
                await asyncio.sleep(0.1); await self.q.put(json.dumps({"id": mid, "result": {}}))
            asyncio.create_task(later())

async def main():
    log = []
    async def on_dialog(p, sid):
        await asyncio.sleep(1.0); log.append("answered")
    c = CDP(WS(), 0.5); c.handlers["Page.javascriptDialogOpening"] = on_dialog
    r = await c.event("Page.fileChooserOpened", session_id="S", timeout=0.5)
    print("event(): returned", r, "| handler log:", log or "[] (handler cancelled: dialog never answered)")
    log.clear()
    c = CDP(WS(answer_after_event=True), 0.5); c.handlers["Page.javascriptDialogOpening"] = on_dialog
    # send() first reads the queued dialog event, runs the handler outside its deadline, then gets its answer
    await c.send("Runtime.evaluate", {}, session_id="S")
    print("send():  completed | handler log:", log)

asyncio.run(main())
