import asyncio
from patchright.async_api import async_playwright
U='http://127.0.0.1:8765/?tag='
async def act(pg, bring=False):
    if bring: await pg.bring_to_front()
    await pg.get_by_role('button', name='Click me').click()
    await pg.get_by_placeholder('type here').click(); await pg.keyboard.type('hi', delay=80)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.connect_over_cdp('http://127.0.0.1:9337'); ctx=b.contexts[0]
        bcdp = await b.new_browser_cdp_session()
        # (1) tabs, act on background tab
        A=await ctx.new_page(); await A.goto(U+'tab-bg'); B=await ctx.new_page(); await B.goto(U+'tab-front'); await asyncio.sleep(1.5)
        await act(A); await asyncio.sleep(1.5)
        # (2) tabs, turn-taking with bring_to_front
        await act(A, bring=True); await act(B, bring=True); await A.goto(U+'tab-turnA'); await B.goto(U+'tab-turnB'); await asyncio.sleep(1)
        await act(A, bring=True); await act(B, bring=True); await asyncio.sleep(1.5)
        # (3) tabs + focus emulation on background tab
        C=await ctx.new_page(); await C.goto(U+'tab-focusemu'); D=await ctx.new_page(); await D.goto(U+'tab-front2'); await asyncio.sleep(1)
        cs = await ctx.new_cdp_session(C); await cs.send('Emulation.setFocusEmulationEnabled', {'enabled': True})
        await act(C); await asyncio.sleep(1.5)
        # (4) separate windows, overlapping (default placement)
        pages=[]
        for tag in ['win1','win2']:
            async with ctx.expect_page() as pi: await bcdp.send('Target.createTarget', {'url': U+tag, 'newWindow': True})
            pages.append(await pi.value)
        await asyncio.sleep(1.5); await act(pages[0]); await act(pages[1]); await asyncio.sleep(1.5)
        # (5) separate windows tiled side by side
        for i,pg in enumerate(pages):
            tid=(await (await ctx.new_cdp_session(pg)).send('Target.getTargetInfo'))['targetInfo']['targetId']
            w=await bcdp.send('Browser.getWindowForTarget', {'targetId': tid})
            await bcdp.send('Browser.setWindowBounds', {'windowId': w['windowId'], 'bounds': {'left': 20+i*620, 'top': 60, 'width': 600, 'height': 700, 'windowState':'normal'}})
        await pages[0].goto(U+'tiled1'); await pages[1].goto(U+'tiled2'); await asyncio.sleep(1.5)
        await act(pages[0]); await act(pages[1]); await act(pages[0]); await asyncio.sleep(2)
asyncio.run(main())
