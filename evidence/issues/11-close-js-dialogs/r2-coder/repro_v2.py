"""V2 repro: three dialogs from one act (alert -> confirm -> prompt) must be reported in the order they opened."""
import asyncio
from abx import cli

class RecCDP:
    async def post(self, *a, **k): pass

async def nosleep(s): pass
cli.asyncio.sleep = nosleep
r = cli.Run(cli.parser().parse_args(["click", "e5"]), {})
r.cdp = RecCDP()
for t, m in [("alert", "first"), ("confirm", "second"), ("prompt", "third")]:
    asyncio.run(r.on_dialog({"type": t, "message": m, "defaultPrompt": ""}, "S1"))
print("\n".join(r.lines))
order = [l.split('"')[1] for l in r.lines]
print("ORDER", order, "OK" if order == ["first", "second", "third"] else "WRONG")
