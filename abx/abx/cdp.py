"""Minimal CDP client over the browser websocket (flattened sessions)."""
import asyncio
import json
from contextlib import suppress

from websockets.asyncio.client import connect


SESSION_GONE = -32001  # Chrome's error code on a session whose target closed: "Session with given id not found."


class CDPError(Exception):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


class CDP:
    def __init__(self, ws, timeout):
        self.ws, self.timeout, self._id = ws, timeout, 0
        self.handlers = {}  # event method -> async fn(params, session_id), run while a call waits for its answer
        self.events = []  # every event read so far, for event() (#8: one may arrive before the call's answer)

    @classmethod
    async def connect(cls, ws_url, *, timeout=15.0):
        return cls(await connect(ws_url, max_size=None, open_timeout=timeout, proxy=None), timeout)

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
        r = await self._read_until(lambda r: r.get("id") == mid, timeout)
        if "error" in r:
            raise CDPError(f"{method}: {r['error'].get('message')}", r["error"].get("code"))
        return r["result"]

    async def _read_until(self, done, timeout):
        """Read messages, running event handlers, until `done(message)`; TimeoutError after `timeout`. Only waiting
        for Chrome counts, not our handlers' pauses (a dialog's), but never past twice the timeout: a page that re-opens
        a dialog as soon as it is answered (while (!confirm(…))) must still end in a timeout (#11 RV1, #8 R1-1)."""
        loop, t = asyncio.get_running_loop(), timeout or self.timeout
        deadline, hard = loop.time() + t, loop.time() + 2 * t
        while True:
            async with asyncio.timeout_at(deadline):
                r = json.loads(await self.ws.recv())
            start = loop.time()
            if await self._on_event(r):
                deadline = min(deadline + loop.time() - start, hard)
            if done(r):
                return r

    async def _on_event(self, r):
        """Keep an event and run its handler; True if a handler ran."""
        if "method" not in r:
            return False
        self.events.append(r)
        if handler := self.handlers.get(r["method"]):
            await handler(r.get("params", {}), r.get("sessionId"))
            return True
        return False

    async def event(self, method, *, session_id=None, timeout=None, where=lambda params: True):
        """Params of the first `method` event for the session whose params pass `where` (one already read, or the next
        to arrive); None after `timeout`."""
        def match(r):
            return r.get("method") == method and r.get("sessionId") == session_id and where(r["params"])
        if not any(map(match, self.events)):
            with suppress(TimeoutError):
                await self._read_until(match, timeout)
        return next((r["params"] for r in self.events if match(r)), None)

    async def attach(self, target_id):
        r = await self.send("Target.attachToTarget", {"targetId": target_id, "flatten": True})
        return r["sessionId"]

    async def close(self):
        await self.ws.close()
