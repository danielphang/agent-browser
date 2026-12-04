import asyncio, subprocess, threading, time, sys, re
from patchright.async_api import async_playwright
S=sys.argv[1]; U='http://127.0.0.1:8765/?tag='
def front_pid():
    asn=subprocess.run(['lsappinfo','front'],capture_output=True,text=True).stdout.strip()
    out=subprocess.run(['lsappinfo','info','-only','pid',asn],capture_output=True,text=True).stdout
    m=re.search(r'pid\s*=\s*(\d+)',out); return int(m.group(1)) if m else None
def test_pid():
    out=subprocess.run(['pgrep','-f',f'MacOS/Google Chrome --user-data-dir={S}/prof-focus3'],capture_output=True,text=True).stdout.split()
    return int(out[0]) if out else None
res={}
async def step(name, coro, secs=2.0):
    subprocess.run(['open','-a','Ghostty']); await asyncio.sleep(1.2)
    pre=front_pid(); tp=test_pid(); stole=False; t_end=time.time()+secs
    task=asyncio.ensure_future(coro)
    while time.time()<t_end or not task.done():
        tp=tp or test_pid()
        if tp and front_pid()==tp: stole=True
        await asyncio.sleep(0.1)
    r=task.result(); res[name]=(stole, pre==tp); return r
async def main():
    async def launch():
        subprocess.run(['open','-gna','Google Chrome','--args',f'--user-data-dir={S}/prof-focus3','--remote-debugging-port=9340','--remote-debugging-address=127.0.0.1','--no-first-run','--no-default-browser-check','about:blank'])
        await asyncio.sleep(3)
    await step('1 launch: open -gna', launch(), 4)
    async with async_playwright() as p:
        b=await p.chromium.connect_over_cdp('http://127.0.0.1:9340'); ctx=b.contexts[0]; bc=await b.new_browser_cdp_session()
        async def mkwin():
            async with ctx.expect_page() as pi: await bc.send('Target.createTarget',{'url':U+'f2','newWindow':True,'focus':False})
            return await pi.value
        pg=await step('2 createTarget newWindow focus:false', mkwin())
        async def acts():
            await pg.get_by_role('button',name='Click me').click(); await pg.get_by_placeholder('type here').click(); await pg.keyboard.type('hello',delay=90)
            await pg.locator('body').aria_snapshot(); await pg.screenshot(path='bg2.png'); await pg.goto(U+'f2b'); await pg.get_by_role('button',name='Click me').click()
        await step('3 goto/click/type/snapshot/screenshot', acts())
        async def bgtab(): await bc.send('Target.createTarget',{'url':U+'f2tab','background':True})
        await step('4 createTarget tab background:true', bgtab())
        async def np(): await ctx.new_page()
        await step('5 ctx.new_page() default', np())
        async def fgwin():
            async with ctx.expect_page() as pi: await bc.send('Target.createTarget',{'url':U+'fg','newWindow':True})
            await pi.value
        await step('6b createTarget newWindow default (control)', fgwin())
        async def btf(): await pg.bring_to_front()
        await step('6 bring_to_front (control)', btf())
    subprocess.run(['open','-a','Ghostty'])
    for k,(stole,pre) in res.items(): print(f'{k:42s} STOLE FOCUS: {stole}' + ('  (test chrome was already front before step!)' if pre else ''))
asyncio.run(main())
