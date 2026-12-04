import asyncio
from patchright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.connect_over_cdp('http://127.0.0.1:9333')
        ctx = b.contexts[0]; pg = await ctx.new_page()
        await pg.goto('http://127.0.0.1:8765/?tag=pr'); await asyncio.sleep(2)
        await pg.click('#btn'); await pg.fill('#inp','hello'); await asyncio.sleep(4)
        await pg.close()
asyncio.run(main())
