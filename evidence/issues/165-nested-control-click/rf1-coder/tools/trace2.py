"""Run one abx command in-process, logging every hit test (point, answer, element box) and every press point."""
import json
import os
import sys

from abx import cli, page

LOG = open(os.environ["TRACE"], "a")
cover, press = page.Tab.cover, page.Tab.press


def log(**k):
    LOG.write(json.dumps(k) + "\n")
    LOG.flush()


async def traced_cover(self, backend_id, x, y, file_ok=False):
    r = await cover(self, backend_id, x, y, file_ok)
    log(kind="hit", x=x, y=y, r=r, box=await self.box(backend_id), scroll=await self.scroll())
    return r


async def traced_press(self, x, y):
    log(kind="press", x=x, y=y, scroll=await self.scroll())
    return await press(self, x, y)

page.Tab.cover, page.Tab.press = traced_cover, traced_press
sys.exit(cli.main(sys.argv[1:]))
