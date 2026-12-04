"""Minimal CDP client over the browser websocket (flattened sessions)."""
import asyncio
import json
from contextlib import suppress

from websockets.asyncio.client import connect


class CDPError(Exception):
    pass


class CDP:
    def __init__(self, ws, timeout):
        self.ws, self.timeout, self._id = ws, timeout, 0
        self.events = []  # events read while waiting for a response, kept for event()

    @classmethod
    async def connect(cls, ws_url, *, timeout=15.0):
        return cls(await connect(ws_url, max_size=None, open_timeout=timeout), timeout)

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        self._id += 1
        msg = {"id": self._id, "method": method, "params": params or {}}
        if session_id:
            msg["sessionId"] = session_id
        await self.ws.send(json.dumps(msg))
        async with asyncio.timeout(timeout or self.timeout):
            while True:
                r = json.loads(await self.ws.recv())
                if r.get("id") == msg["id"]:
                    if "error" in r:
                        raise CDPError(f"{method}: {r['error'].get('message')}")
                    return r["result"]
                if "method" in r:
                    self.events.append(r)

    async def event(self, method, *, session_id=None, timeout=None):
        """Params of the first `method` event for the session (one already read, or the next to arrive); None after
        `timeout`."""
        def find():
            return next((r["params"] for r in self.events if r["method"] == method and r.get("sessionId") == session_id),
                        None)
        with suppress(TimeoutError):
            async with asyncio.timeout(timeout or self.timeout):
                while find() is None:
                    if "method" in (r := json.loads(await self.ws.recv())):
                        self.events.append(r)
        return find()

    async def attach(self, target_id):
        r = await self.send("Target.attachToTarget", {"targetId": target_id, "flatten": True})
        return r["sessionId"]

    async def close(self):
        await self.ws.close()
