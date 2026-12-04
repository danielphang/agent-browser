(() => {
const page = location.pathname + location.search, buf = [];
const push = o => { buf.push(Object.assign({page, wall: Date.now()}, o)); };
const flush = () => { if (!buf.length) return; const b = JSON.stringify(buf.splice(0)); navigator.sendBeacon('/log', b); };
setInterval(flush, 200); addEventListener('pagehide', flush);
const d = el => el && (el.id || (el.closest && el.closest('[id]') && el.closest('[id]').id) || el.tagName);
addEventListener('mousemove', e => push({t: 'mm', ts: e.timeStamp, x: e.clientX, y: e.clientY, b: e.buttons, tr: e.isTrusted, co: e.getCoalescedEvents ? e.getCoalescedEvents().length : -1}), true);
['mousedown','mouseup','click'].forEach(ty => addEventListener(ty, e => { const r = e.target.getBoundingClientRect();
  push({t: ty, ts: e.timeStamp, x: e.clientX, y: e.clientY, el: d(e.target), b: e.buttons, btn: e.button, detail: e.detail, tr: e.isTrusted,
        rx: +((e.clientX - r.x) / r.width).toFixed(3), ry: +((e.clientY - r.y) / r.height).toFixed(3), sx: e.screenX, sy: e.screenY}); }, true));
['keydown','keyup','keypress'].forEach(ty => addEventListener(ty, e => push({t: ty, ts: e.timeStamp, key: e.key, code: e.code, kc: e.keyCode, which: e.which,
  loc: e.location, sh: e.shiftKey, meta: e.metaKey, rep: e.repeat, tr: e.isTrusted, el: d(e.target)}), true));
addEventListener('wheel', e => push({t: 'wheel', ts: e.timeStamp, dy: e.deltaY, mode: e.deltaMode, x: e.clientX, y: e.clientY, tr: e.isTrusted}), {capture: true, passive: true});
addEventListener('focus', () => push({t: 'focus', hf: document.hasFocus()})); addEventListener('blur', () => push({t: 'blur', hf: document.hasFocus()}));
push({t: 'load', wd: navigator.webdriver, vis: document.visibilityState, hf: document.hasFocus()});
})();
