"""Positive/negative controls for the extended probe page, driven by raw CDP (NOT abx). Validates that the fixtures
and counters t_abx.py relies on actually work. Port 9335, throwaway profile under argv[1], server on 8772.
Run: uv run --project abx python evidence/02-tests-r1/validate_probe.py <scratch dir>"""
import asyncio, json, random, re, subprocess, sys, time, urllib.request
import websockets

S = sys.argv[1]; PROF = S + '/profile'; LOG = S + '/probe.jsonl'
SC = '/Users/dphang/dev/agent-browser/stealth-check'
PORT = 9335; WEB = 8772; BASE = f'http://127.0.0.1:{WEB}'


def front():
    asn = subprocess.run(['lsappinfo', 'front'], capture_output=True, text=True).stdout.strip()
    return subprocess.run(['lsappinfo', 'info', '-only', 'bundleid', asn], capture_output=True, text=True).stdout.strip()


class C:
    def __init__(s, ws): s.ws = ws; s.i = 0

    async def send(s, m, p=None, sid=None):
        s.i += 1; msg = {'id': s.i, 'method': m, 'params': p or {}}
        if sid: msg['sessionId'] = sid
        await s.ws.send(json.dumps(msg))
        while True:
            r = json.loads(await s.ws.recv())
            if r.get('id') == s.i:
                if 'error' in r: raise RuntimeError(f'{m}: {r["error"]}')
                return r['result']


def lines():
    out = []
    for l in open(LOG).read().splitlines():
        try: out.append(json.loads(l))
        except ValueError: pass
    return out


def latest(page, tag):
    ls = [l for l in lines() if l.get('page', '').endswith(page) and l.get('tag') == tag]
    return max(ls, key=lambda l: l['wall']) if ls else None


async def main():
    open(LOG, 'a').close()
    srv = subprocess.Popen([sys.executable, SC + '/server.py', SC + '/www', LOG, str(WEB)])
    pre = front(); print('front before launch:', pre)
    subprocess.run(['open', '-na', 'Google Chrome', '--args', f'--user-data-dir={PROF}', f'--remote-debugging-port={PORT}',
                    '--remote-debugging-address=127.0.0.1', '--no-first-run', '--no-default-browser-check'])
    for _ in range(150):
        try:
            v = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/version', timeout=0.3)); break
        except OSError: time.sleep(0.1)
    m = re.search(r'"([^"]+)"', pre)
    if m: subprocess.run(['open', '-b', m.group(1)])
    time.sleep(1); print('front after restore:', front())
    pid = subprocess.run(['pgrep', '-f', f'MacOS/Google Chrome .*--user-data-dir={PROF}'], capture_output=True, text=True).stdout.split()
    print('chrome main pid', pid, 'cmd:', subprocess.run(['ps', '-o', 'command=', '-p', pid[0]], capture_output=True, text=True).stdout.strip())
    try:
        await body(v)
    finally:
        time.sleep(1)
        subprocess.run(['pkill', '-f', f'user-data-dir={PROF}']); srv.terminate(); time.sleep(1)
        subprocess.run(['pkill', '-9', '-f', f'user-data-dir={PROF}'])
    print('distinct (webdriver, cdpEver) across all log lines:', {(l.get('webdriver'), l.get('cdpEver')) for l in lines()})


async def body(v):
    ws = await websockets.connect(v['webSocketDebuggerUrl'], max_size=None); c = C(ws)
    tid = (await c.send('Target.createTarget', {'url': 'about:blank', 'newWindow': True, 'focus': False}))['targetId']
    sid = (await c.send('Target.attachToTarget', {'targetId': tid, 'flatten': True}))['sessionId']
    await c.send('Emulation.setFocusEmulationEnabled', {'enabled': True}, sid)
    named = {}

    async def load(url):
        await c.send('Page.navigate', {'url': url}, sid); await asyncio.sleep(2)
        ax = (await c.send('Accessibility.getFullAXTree', {}, sid))['nodes']
        named.clear()
        named.update({(n.get('role', {}).get('value'), n.get('name', {}).get('value')): n for n in ax if not n.get('ignored')})

    await load(BASE + '/index.html?tag=val')
    for k in [('link', 'Special offers'), ('textbox', 'Email confirm'), ('link', 'Hidden deal'), ('button', 'Covered button'),
              ('link', 'Open page two'), ('textbox', 'Name field'), ('button', 'Inner button'), ('button', 'Far button'),
              ('button', 'Load more'), ('button', 'Click me')]:
        n = named.get(k); url = [p['value']['value'] for p in (n or {}).get('properties', []) if p['name'] == 'url']
        print('AX', k, 'present' if n else 'ABSENT', n and n.get('backendDOMNodeId'), url)

    async def centre(key):
        q = (await c.send('DOM.getContentQuads', {'backendNodeId': named[key]['backendDOMNodeId']}, sid))['quads'][0]
        return (q[0] + q[4]) / 2, (q[1] + q[5]) / 2

    pos = [400.0, 300.0]

    async def move_click(x, y, steps=20, click=True):
        x0, y0 = pos
        for i in range(1, steps + 1):
            await c.send('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': x0 + (x - x0) * i / steps,
                                                      'y': y0 + (y - y0) * i / steps + 5 * (i % 3)}, sid)
            await asyncio.sleep(0.012)
        await c.send('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': x, 'y': y}, sid)
        pos[:] = [x, y]
        if click:
            await c.send('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': x, 'y': y, 'button': 'left', 'buttons': 1, 'clickCount': 1}, sid)
            await asyncio.sleep(0.08)
            await c.send('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': x, 'y': y, 'button': 'left', 'buttons': 0, 'clickCount': 1}, sid)
        await asyncio.sleep(0.3)

    await move_click(*await centre(('button', 'Click me')))
    await move_click(*await centre(('textbox', 'Name field')))
    for ch in 'Hi!':
        shift = ch in 'H!'
        code = {'H': 'KeyH', 'i': 'KeyI', '!': 'Digit1'}[ch]; kc = {'H': 72, 'i': 73, '!': 49}[ch]
        if shift: await c.send('Input.dispatchKeyEvent', {'type': 'rawKeyDown', 'key': 'Shift', 'code': 'ShiftLeft', 'windowsVirtualKeyCode': 16, 'modifiers': 8}, sid)
        await c.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': ch, 'code': code, 'windowsVirtualKeyCode': kc, 'text': ch, 'modifiers': 8 if shift else 0}, sid)
        await asyncio.sleep(random.uniform(0.05, 0.12))
        await c.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': ch, 'code': code, 'windowsVirtualKeyCode': kc, 'modifiers': 8 if shift else 0}, sid)
        if shift: await c.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Shift', 'code': 'ShiftLeft', 'windowsVirtualKeyCode': 16}, sid)
        await asyncio.sleep(random.uniform(0.08, 0.3))
    # covered button: a raw click at its centre lands on the overlay (covered counter must stay 0)
    await move_click(*await centre(('button', 'Covered button')))
    # positive control: raw click on the opacity-0 honeypot link must be counted (then it navigates to a 404)
    await move_click(*await centre(('link', 'Special offers')))
    await asyncio.sleep(1.5)
    l = latest('index.html', 'val'); x = l['x']
    print('VALUE typebox', repr(l['fields'].get('typebox')))
    print('CLICKS (el, moves incl coalesced, move events, buttons, upButtons, hold, vis, focus)',
          [(k['el'], k['moves'], k['movesEv'], k['buttons'], k['upButtons'], k['hold'], k['vis'], k['focus']) for k in x['clicks']])
    print('KEYS', [(k['ty'], k['key'], k['code'], k['kc'], k['sh']) for k in x['keys']])
    print('HP', x['hp'], 'covered', x['covered'], 'progFocus', x['progFocus'], 'zeroMoves', x['zeroMoves'], 'firstMove', x['firstMove'])
    print('inputs', l['inputs'], 'inputHidden', l['inputHidden'], 'inputUnfocused', l['inputUnfocused'])

    await load(BASE + '/index.html?tag=val2')
    pos[:] = [400, 300]
    await move_click(400, 300, click=False)
    for _ in range(4):
        await c.send('Input.dispatchMouseEvent', {'type': 'mouseWheel', 'x': pos[0], 'y': pos[1], 'deltaX': 0, 'deltaY': 100}, sid)
        await asyncio.sleep(0.06)
    await asyncio.sleep(1.5)
    l = latest('index.html', 'val2'); print('after 4 page wheels: scrollY', l['scrollY'], 'wheels', l['x']['wheels'], 'scrollNoWheel', l['x']['scrollNoWheel'])
    # negative control: programmatic scroll must be counted as scroll-without-wheel
    w = (await c.send('Page.createIsolatedWorld', {'frameId': tid, 'worldName': 'val'}, sid))['executionContextId']
    await c.send('Runtime.evaluate', {'expression': 'window.scrollTo(0, 1500)', 'contextId': w}, sid)
    await asyncio.sleep(1.5)
    l = latest('index.html', 'val2'); print('after scrollTo (negative control): scrollY', l['scrollY'], 'scrollNoWheel', l['x']['scrollNoWheel'], l['x']['noWheelLog'])
    # wheel inside the scroll div scrolls the div
    await c.send('Runtime.evaluate', {'expression': 'window.scrollTo(0, 0)', 'contextId': w}, sid)
    await asyncio.sleep(0.5)
    q = (await c.send('DOM.getContentQuads', {'backendNodeId': named[('button', 'Inner button')]['backendDOMNodeId']}, sid))['quads'][0]
    print('inner button quad', [round(v_) for v_ in q])
    lm = (await c.send('Page.getLayoutMetrics', {}, sid))['cssVisualViewport']
    print('visual viewport', lm)
    # delayed render (JS click here = untrusted: negative control for untrustedInput)
    await c.send('Runtime.evaluate', {'expression': 'document.getElementById("loadmore").click()', 'contextId': w}, sid)
    await asyncio.sleep(0.5)
    ev = lambda e: c.send('Runtime.evaluate', {'expression': e, 'contextId': w, 'returnByValue': True}, sid)
    t1 = (await ev('document.body.innerText.includes("Delayed content ready")'))['result']['value']
    await asyncio.sleep(3)
    t2 = (await ev('document.body.innerText.includes("Delayed content ready")'))['result']['value']
    print('delayed content: at 0.5 s', t1, '; at 3.5 s', t2)
    await asyncio.sleep(1.2)
    l = latest('index.html', 'val2'); print('untrustedInput after JS el.click() (negative control, expect True):', l['untrustedInput'])

    await load(BASE + '/index.html?tag=val3')
    # wheel with the pointer over the scroll div scrolls the div (scroll-container fixture)
    sq = (await c.send('DOM.getContentQuads', {'backendNodeId': named[('button', 'Inner button')]['backendDOMNodeId']}, sid))['quads'][0]
    print('inner button quad (must be below the visual viewport)', [round(v_) for v_ in sq])
    w = (await c.send('Page.createIsolatedWorld', {'frameId': tid, 'worldName': 'val'}, sid))['executionContextId']
    r = (await c.send('Runtime.evaluate', {'expression': 'JSON.stringify(document.getElementById("sdiv").getBoundingClientRect())', 'contextId': w, 'returnByValue': True}, sid))['result']['value']
    b = json.loads(r); await move_click(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2, click=False)
    for _ in range(5):
        await c.send('Input.dispatchMouseEvent', {'type': 'mouseWheel', 'x': pos[0], 'y': pos[1], 'deltaX': 0, 'deltaY': 100}, sid)
        await asyncio.sleep(0.06)
    await asyncio.sleep(1.5)
    l = latest('index.html', 'val3'); print('after 5 wheels over sdiv: sdivTop', l['sdivTop'], 'page scrollY', l['scrollY'], 'scrollNoWheel', l['x']['scrollNoWheel'])
    await c.send('Runtime.evaluate', {'expression': 'document.getElementById("sdiv").scrollTop=0', 'contextId': w}, sid)
    await asyncio.sleep(1.5)
    before = {t['targetId'] for t in (await c.send('Target.getTargets'))['targetInfos']}
    pos[:] = [300, 300]
    import threading
    cpid = int(subprocess.run(['pgrep', '-f', f'MacOS/Google Chrome .*--user-data-dir={PROF}'], capture_output=True, text=True).stdout.split()[0])
    subprocess.run(['open', '-a', 'Ghostty']); await asyncio.sleep(1.0)
    samples = []; stop = threading.Event()
    def mon():
        while not stop.is_set():
            out = subprocess.run(['lsappinfo', 'info', '-only', 'pid', subprocess.run(['lsappinfo', 'front'], capture_output=True, text=True).stdout.strip()], capture_output=True, text=True).stdout
            m_ = re.search(r'pid\s*=\s*(\d+)', out); samples.append(int(m_.group(1)) if m_ else None); time.sleep(0.1)
    th = threading.Thread(target=mon, daemon=True); th.start(); await asyncio.sleep(0.5)
    pre_samples = list(samples)
    await move_click(*await centre(('link', 'Open page two')))
    await asyncio.sleep(2)
    stop.set(); th.join()
    print('focus: test chrome pid', cpid, 'front before click', set(pre_samples), 'front pids during/after _blank click', sorted(set(samples[len(pre_samples):]), key=str),
          'STOLE' if cpid in samples[len(pre_samples):] else 'no steal')
    new = [t for t in (await c.send('Target.getTargets'))['targetInfos'] if t['targetId'] not in before]
    print('new targets after _blank noopener click (type, url, openerId==agent target):',
          [(t['type'], t['url'], t.get('openerId') == tid, t.get('openerId')) for t in new])
    print('front during run:', front())

    await c.send('Page.navigate', {'url': BASE + '/slow.html?tag=val'}, sid)
    lens = []
    for _ in range(14):
        await asyncio.sleep(0.3)
        try:
            w = (await c.send('Page.createIsolatedWorld', {'frameId': tid, 'worldName': 'val'}, sid))['executionContextId']
            lens.append((await c.send('Runtime.evaluate', {'expression': 'document.body.innerText.length', 'contextId': w, 'returnByValue': True}, sid))['result']['value'])
        except RuntimeError as e:
            lens.append(str(e)[:40])
    print('slow.html innerText length every 300 ms:', lens)
    await c.send('Page.navigate', {'url': BASE + '/challenge.html?tag=val'}, sid); await asyncio.sleep(1.5)
    w = (await c.send('Page.createIsolatedWorld', {'frameId': tid, 'worldName': 'val'}, sid))['executionContextId']
    print('challenge.html title:', (await c.send('Runtime.evaluate', {'expression': 'document.title', 'contextId': w, 'returnByValue': True}, sid))['result']['value'])
    await ws.close()


asyncio.run(main())
