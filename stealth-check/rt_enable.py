import asyncio, json, sys, urllib.request, websockets
async def main():
    tabs=json.load(urllib.request.urlopen('http://127.0.0.1:9333/json'))
    t=[x for x in tabs if 'tag=baseline' in x['url']][0]
    async with websockets.connect(t['webSocketDebuggerUrl'], max_size=None) as ws:
        await ws.send(json.dumps({'id':1,'method':'Runtime.enable'})); await asyncio.sleep(4)
asyncio.run(main())
