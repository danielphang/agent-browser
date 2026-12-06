"""Run one abx command in-process with Tab.cover traced: each hit test's point, answer, viewport and element box."""
import json
import os
import sys

from abx import cli, page

LOG = open(os.environ["TRACE"], "a")
orig = page.Tab.cover


async def cover(self, backend_id, x, y, file_ok=False):
    r = await orig(self, backend_id, x, y, file_ok)
    LOG.write(json.dumps({"cmd": sys.argv[1:], "x": x, "y": y, "r": r, "vp": await self.viewport(),
                          "box": await self.box(backend_id)}) + "\n")
    LOG.flush()
    return r

page.Tab.cover = cover
sys.exit(cli.main(sys.argv[1:]))
