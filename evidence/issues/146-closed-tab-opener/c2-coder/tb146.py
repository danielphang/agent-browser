import traceback
from abx import cli
orig = cli.Run.check_status
async def traced(self, *a, **k):
    try:
        return await orig(self, *a, **k)
    except Exception:
        with open(__file__ + ".log", "a") as f:
            f.write(f"TRACE check_status args={a} tab={self.tab.target_id}\n" + traceback.format_exc())
        raise
cli.Run.check_status = traced
