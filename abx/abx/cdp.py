"""Minimal CDP client over the browser websocket (flattened sessions)."""
import asyncio
import json

from websockets.asyncio.client import connect


class CDPError(Exception):
    pass


class CDP:
    def __init__(self, ws, timeout):
        self.ws, self.timeout, self._id = ws, timeout, 0
        self.handlers = {}  # event method -> async fn(params, session_id), run while a call waits for its answer

    @classmethod
    async def connect(cls, ws_url, *, timeout=15.0):
        return cls(await connect(ws_url, max_size=None, open_timeout=timeout), timeout)

    async def post(self, method, params=None, *, session_id=None):
        """Send without waiting for the answer (safe inside an event handler; the answer is skipped)."""
        self._id += 1
        msg = {"id": self._id, "method": method, "params": params or {}}
        if session_id:
            msg["sessionId"] = session_id
        await self.ws.send(json.dumps(msg))
        return msg["id"]

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        mid = await self.post(method, params, session_id=session_id)
        loop, t = asyncio.get_running_loop(), timeout or self.timeout
        # only waiting for Chrome counts, not our handlers' pauses, but never past twice the timeout: a page that
        # re-opens a dialog as soon as it is answered (while (!confirm(…))) must still end in a timeout (#11 RV1)
        deadline, hard = loop.time() + t, loop.time() + 2 * t
        while True:
            async with asyncio.timeout_at(deadline):
                r = json.loads(await self.ws.recv())
            if handler := self.handlers.get(r.get("method")):
                start = loop.time()
                await handler(r.get("params", {}), r.get("sessionId"))
                deadline = min(deadline + loop.time() - start, hard)
            if r.get("id") == mid:
                if "error" in r:
                    raise CDPError(f"{method}: {r['error'].get('message')}")
                return r["result"]

    async def attach(self, target_id):
        r = await self.send("Target.attachToTarget", {"targetId": target_id, "flatten": True})
        return r["sessionId"]

    async def close(self):
        await self.ws.close()
