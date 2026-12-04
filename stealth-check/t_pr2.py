import asyncio, time
from patchright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        t0=time.time(); b = await p.chromium.connect_over_cdp('http://127.0.0.1:9333'); print('connect_s', round(time.time()-t0,2))
        pg = await b.contexts[0].new_page(); await pg.goto('http://127.0.0.1:8765/?tag=pr2'); await asyncio.sleep(2)
        snap = await pg.locator('body').aria_snapshot(); print('aria_snapshot:', snap.replace('\n',' / ')[:160])
        print('eval:', await pg.evaluate('document.title'))
        await pg.screenshot(path='pr2.png'); print('screenshot ok')
        await pg.get_by_role('button', name='Click me').click()
        await pg.get_by_placeholder('type here').click(); await pg.keyboard.type('hello', delay=120)
        await asyncio.sleep(4); await pg.close()
asyncio.run(main())
