import asyncio, json, websockets, urllib.request
PORT=9333
async def main():
    v=json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/version'))
    ws=await websockets.connect(v['webSocketDebuggerUrl'],max_size=None); i=0
    async def send(m,p=None,sid=None):
        nonlocal i; i+=1; msg={'id':i,'method':m,'params':p or {}}
        if sid: msg['sessionId']=sid
        await ws.send(json.dumps(msg))
        while True:
            r=json.loads(await ws.recv())
            if r.get('id')==i: return r.get('result',r)
    html='<a id=a href="http://127.0.0.1:8771/" target=_blank rel=noopener style="font-size:60px">NOOPENER</a><br><a href="http://127.0.0.1:8771/" target=_blank style="font-size:60px">PLAIN</a>'
    tid=(await send('Target.createTarget',{'url':'data:text/html,'+html,'newWindow':True,'focus':False}))['targetId']
    await asyncio.sleep(1.5)
    sid=(await send('Target.attachToTarget',{'targetId':tid,'flatten':True}))['sessionId']
    for y in (40,110):
        before={t['targetId'] for t in (await send('Target.getTargets'))['targetInfos']}
        for typ,b in (('mouseMoved',0),('mousePressed',1),('mouseReleased',0)):
            await send('Input.dispatchMouseEvent',{'type':typ,'x':60,'y':y,'button':'left' if typ!='mouseMoved' else 'none','buttons':b,'clickCount':1},sid); await asyncio.sleep(0.08)
        await asyncio.sleep(1.5)
        new=[t for t in (await send('Target.getTargets'))['targetInfos'] if t['targetId'] not in before]
        print('y',y,[(t['type'],t.get('openerId')==tid,t.get('canAccessOpener'),t['url'][:30]) for t in new])
        for t in new: await send('Target.closeTarget',{'targetId':t['targetId']})
    await send('Target.closeTarget',{'targetId':tid})
asyncio.run(main())
