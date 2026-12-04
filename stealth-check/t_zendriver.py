import asyncio, zendriver as zd
async def main():
    b = await zd.start(host='127.0.0.1', port=9333)
    tab = await b.get('http://127.0.0.1:8765/?tag=zd', new_tab=True)
    await asyncio.sleep(2)
    btn = await tab.select('#btn'); await btn.mouse_click(); await asyncio.sleep(1)
    inp = await tab.select('#inp'); await inp.mouse_click(); await inp.send_keys('hello'); await asyncio.sleep(1)
    tab2 = await b.get('http://127.0.0.1:8765/?tag=zd-js', new_tab=True)
    await asyncio.sleep(2); btn2 = await tab2.select('#btn'); await btn2.click()
    await asyncio.sleep(3)
asyncio.run(main())
