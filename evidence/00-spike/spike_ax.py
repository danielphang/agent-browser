import asyncio, json, sys, websockets, urllib.request, time
PORT=9333
class C:
    def __init__(s,ws): s.ws=ws; s.i=0
    async def send(s,method,params=None,sid=None):
        s.i+=1; m={'id':s.i,'method':method,'params':params or {}}
        if sid: m['sessionId']=sid
        await s.ws.send(json.dumps(m))
        while True:
            r=json.loads(await s.ws.recv())
            if r.get('id')==s.i:
                if 'error' in r: raise RuntimeError(f"{method}: {r['error']}")
                return r['result']
async def conn():
    v=json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/version'))
    ws=await websockets.connect(v['webSocketDebuggerUrl'],max_size=None); return ws,C(ws)
async def attach(c,tid):
    return (await c.send('Target.attachToTarget',{'targetId':tid,'flatten':True}))['sessionId']
async def main():
    ws,c=await conn()
    tid=(await c.send('Target.createTarget',{'url':'http://127.0.0.1:8765/index.html','newWindow':True,'focus':False}))['targetId']
    await asyncio.sleep(3)
    sid=await attach(c,tid)
    t=time.time(); ax=(await c.send('Accessibility.getFullAXTree',{},sid))['nodes']
    print('AX nodes',len(ax),'in',round(time.time()-t,3),'s')
    want={}
    for n in ax:
        role=n.get('role',{}).get('value'); name=n.get('name',{}).get('value')
        if role in ('button','textbox'): want[role]=n['backendDOMNodeId']; print(role,repr(name),n['backendDOMNodeId'])
    await ws.close()
    # reconnect: are backend ids still valid?
    ws,c=await conn(); sid=await attach(c,tid)
    q=(await c.send('DOM.getContentQuads',{'backendNodeId':want['button']},sid))['quads'][0]
    print('quad after reconnect',[round(x) for x in q])
    w=(await c.send('Page.createIsolatedWorld',{'frameId':tid,'worldName':'w'+str(time.time())},sid))['executionContextId']
    obj=(await c.send('DOM.resolveNode',{'backendNodeId':want['button'],'executionContextId':w},sid))['object']
    r=await c.send('Runtime.callFunctionOn',{'objectId':obj['objectId'],'functionDeclaration':'function(){const r=this.getBoundingClientRect();const e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {vis:getComputedStyle(this).visibility,hit:e===this||this.contains(e),txt:this.textContent}}','returnByValue':True},sid)
    print('isolated eval',r['result']['value'])
    x=(q[0]+q[2])/2; y=(q[1]+q[5])/2
    for typ in ('mouseMoved','mousePressed','mouseReleased'):
        await c.send('Input.dispatchMouseEvent',{'type':typ,'x':x,'y':y,'button':'left' if typ!='mouseMoved' else 'none','clickCount':1},sid)
        await asyncio.sleep(0.08)
    q=(await c.send('DOM.getContentQuads',{'backendNodeId':want['textbox']},sid))['quads'][0]
    x=(q[0]+q[2])/2; y=(q[1]+q[5])/2
    for typ in ('mouseMoved','mousePressed','mouseReleased'):
        await c.send('Input.dispatchMouseEvent',{'type':typ,'x':x,'y':y,'button':'left' if typ!='mouseMoved' else 'none','clickCount':1},sid); await asyncio.sleep(0.08)
    for ch in 'hi':
        await c.send('Input.dispatchKeyEvent',{'type':'keyDown','text':ch,'key':ch},sid); await asyncio.sleep(0.07)
        await c.send('Input.dispatchKeyEvent',{'type':'keyUp','key':ch},sid); await asyncio.sleep(0.1)
    await asyncio.sleep(2.5)
    await ws.close()
    print('target',tid)
asyncio.run(main())
