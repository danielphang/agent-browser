// Probe shared by every page in stealth-check/www. The page POSTs its own measurements to /log (server.py appends
// one JSON line per POST), so reading results never needs a driver to attach.
// Original probes (fields kept for older scripts): (1) navigator.webdriver (2) openfingerprint 2026 CDP probe
// (prepareStackTrace via console.debug in a fresh iframe) (3) legacy stack-getter probe (dead on Chrome>=137, control)
// (4) framework globals (5) UA brands (6) trusted input events, hidden/unfocused input.
// abx additions (field `x`): per-click moves/buttons/hold/offset, key events, wheel vs scroll, focus/blur log,
// honeypot hits, programmatic focus, field values, mouse-move origin.
// issue #72: key events log `loc` (KeyboardEvent.location: 1 = left modifier, C13).
// issue #16 (fields `hw`, `ctx`, `b3`): A4 headless traits, A11 main/iframe/worker agreement, B3 evaluate stack frames.
(() => {
const tag = new URLSearchParams(location.search).get('tag') || 'none';
const pid = Math.random().toString(36).slice(2, 10);          // one id per page load
const sticky = {cdp:false, legacy:false, untrusted:false, inputHidden:0, inputUnfocused:0, inputs:0};
let events = [];
function cdpProbe(){ const f=document.createElement('iframe'); f.style.display='none'; document.body.appendChild(f);
  try{ const w=f.contentWindow; let hit=false; const e=new w.Error(); w.Error.prepareStackTrace=(x)=>{ if(x===e) hit=true; return ''}; w.console.debug(e); return hit } finally { f.remove() } }
function legacyProbe(){ let hit=false; const e=new Error(); Object.defineProperty(e,'stack',{get(){hit=true;return ''}}); console.debug(e); return hit }
['mousedown','mouseup','click','keydown','mousemove'].forEach(t=>addEventListener(t,ev=>{ if(!ev.isTrusted) sticky.untrusted=true; if(t!=='mousemove'){sticky.inputs++; if(document.visibilityState!=='visible') sticky.inputHidden++; if(!document.hasFocus() && !(t==='mousedown' && window!==top)) sticky.inputUnfocused++;} if(t!=='mousemove'||events.length<200) events.push(t[0]+(ev.isTrusted?'':'!')) },true));

// ---- abx additions -----------------------------------------------------------------------------------------------
const X = {mmEv:0, mmRaw:0, sinceUpEv:0, sinceUpRaw:0, firstMove:null, zeroMoves:0, clicks:[], keys:[], inputEv:[], wheels:0,
  scrolls:0, scrollNoWheel:0, noWheelLog:[], focusLog:[], hp:{link:0, input:0, inputKeys:0}, covered:0, progFocus:0,
  progFocusLog:[], changes:[], lastWheel:-1e9, lastDown:{t:-1e9, el:null}};
const now = () => performance.now();
const desc = el => !el ? null : (el.id || (el.closest && el.closest('[id]') && el.closest('[id]').id) || el.tagName.toLowerCase());
addEventListener('mousemove', ev => {
  const raw = (ev.getCoalescedEvents && ev.getCoalescedEvents().length) || 1;   // count coalesced moves too
  X.mmEv++; X.mmRaw += raw; X.sinceUpEv++; X.sinceUpRaw += raw;
  if (!X.firstMove) X.firstMove = [ev.clientX, ev.clientY];
  if (ev.clientX === 0 && ev.clientY === 0) X.zeroMoves++;
  kick(); }, true);
// #183: the pointer leaving the document as an exit-intent script sees it: a mouseleave of the document or <html>, a
// mouseout to no element.
X.leaves = [];
const left = (ty, ev) => { if (X.leaves.length < 100) X.leaves.push({ty, x: ev.clientX, y: ev.clientY, wall: Date.now()}); kick(); };
document.addEventListener('mouseleave', ev => {
  if (ev.target === document || ev.target === document.documentElement) left('mouseleave', ev); }, true);
document.addEventListener('mouseout', ev => { if (!ev.relatedTarget) left('mouseout', ev); }, true);
addEventListener('mousedown', ev => {
  const el = ev.target, r = el.getBoundingClientRect ? el.getBoundingClientRect() : {x:0,y:0,width:1,height:1};
  X.lastDown = {t: now(), el};
  if (X.clicks.length < 100) X.clicks.push({el: desc(el), moves: X.sinceUpRaw, movesEv: X.sinceUpEv, buttons: ev.buttons,
    button: ev.button, tr: ev.isTrusted, x: ev.clientX, y: ev.clientY,
    dx: +((ev.clientX - (r.x + r.width/2)) / (r.width || 1)).toFixed(3), dy: +((ev.clientY - (r.y + r.height/2)) / (r.height || 1)).toFixed(3),
    t: Math.round(now()), wall: Date.now(), hold: null, upButtons: null, clicked: false, vis: document.visibilityState, focus: document.hasFocus()});
  if (el.closest && el.closest('#hp-link')) X.hp.link++;
  if (el.closest && el.closest('#covered')) X.covered++;
  kick(); }, true);
addEventListener('mouseup', ev => {
  const c = X.clicks[X.clicks.length - 1];
  if (c && c.hold === null) { c.hold = Math.round(now() - c.t); c.upButtons = ev.buttons; }
  X.sinceUpEv = 0; X.sinceUpRaw = 0; kick(); }, true);
addEventListener('click', ev => {
  const c = X.clicks[X.clicks.length - 1]; if (c) c.clicked = desc(ev.target);
  if (ev.target.closest && ev.target.closest('#hp-link')) X.hp.link++;
  if (ev.target.closest && ev.target.closest('#covered')) X.covered++;
  kick(); }, true);
['keydown', 'keyup'].forEach(t => addEventListener(t, ev => {
  if (X.keys.length < 800) X.keys.push({ty: t === 'keydown' ? 'd' : 'u', key: ev.key, code: ev.code, kc: ev.keyCode,
    sh: ev.shiftKey, meta: ev.metaKey, loc: ev.location, rep: ev.repeat, t: Math.round(ev.timeStamp * 10) / 10, wall: Date.now(), el: desc(ev.target)});
  if (t === 'keydown' && ev.target.id === 'hp-input') X.hp.inputKeys++;
  kick(); }, true));
// text-input events (issue #10): inputType, data, trust; composition events would mean an IME path
['beforeinput', 'input', 'compositionstart', 'compositionend'].forEach(t => addEventListener(t, ev => {
  if (X.inputEv.length < 800) X.inputEv.push({ty: t, it: ev.inputType || null, data: ev.data, tr: ev.isTrusted,
    wall: Date.now(), el: desc(ev.target)});
  kick(); }, true));
// #347: pointer events while a button is down (a drag): each pointerdown, pointermove with a button held, pointerup and
// pointercancel, with its trust, buttons, point and time.
X.held = [];
['pointerdown', 'pointermove', 'pointerup', 'pointercancel'].forEach(t => addEventListener(t, ev => {
  if ((t !== 'pointermove' || ev.buttons) && X.held.length < 400)
    X.held.push({ty: t.slice(7), b: ev.buttons, tr: ev.isTrusted, x: ev.clientX, y: ev.clientY,
      t: Math.round(ev.timeStamp * 10) / 10, wall: Date.now()});
  kick(); }, true));
addEventListener('wheel', ev => { X.wheels++; X.lastWheel = now(); kick(); }, {capture: true, passive: true});
document.addEventListener('scroll', ev => {
  X.scrolls++;
  // A scroll with no wheel in the last second (after the first 1.5 s of the page) = programmatic scroll (C7/C11).
  if (now() - X.lastWheel > 1000 && now() > 1500) {
    X.scrollNoWheel++;
    if (X.noWheelLog.length < 20) X.noWheelLog.push({el: ev.target === document ? 'document' : desc(ev.target), t: Math.round(now())});
  }
  kick(); }, true);
document.addEventListener('focusin', ev => {
  const el = ev.target;
  if (el.id === 'hp-input') X.hp.input++;
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) {
    // focus of a field with no mousedown on it in the preceding 2 s = programmatic focus (C12)
    if (!(X.lastDown.el && (X.lastDown.el === el || el.contains(X.lastDown.el)) && now() - X.lastDown.t < 2000)) {
      X.progFocus++; if (X.progFocusLog.length < 20) X.progFocusLog.push(desc(el)); }
  }
  kick(); }, true);
['input', 'change'].forEach(t => document.addEventListener(t, ev => {
  if (!ev.isTrusted) sticky.untrusted = true;
  if (X.changes.length < 100) X.changes.push({ty: t, el: desc(ev.target), value: ev.target.value, trusted: ev.isTrusted, wall: Date.now()});
  kick(); }, true));
const flog = ty => { if (X.focusLog.length < 300) X.focusLog.push({ty, wall: Date.now(), hf: document.hasFocus(), vis: document.visibilityState}); kick(); };
addEventListener('focus', () => flog('focus'));
addEventListener('blur', () => flog('blur'));
document.addEventListener('visibilitychange', () => flog('vis:' + document.visibilityState));

// ---- issue #16 ---------------------------------------------------------------------------------------------------
// A4: WebGL renderer (SwiftShader/llvmpipe = headless or no GPU), screen size, Notification permission vs
// permissions.query (headless: denied vs prompt). outer/inner sizes are logged as `outer`/`inner` below.
const HW = {gl: null, screen: [screen.width, screen.height],
  notif: typeof Notification === 'undefined' ? null : Notification.permission, notifQuery: null};
try { const g = document.createElement('canvas').getContext('webgl'), ext = g && g.getExtension('WEBGL_debug_renderer_info');
  HW.gl = g && g.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : g.RENDERER); } catch {}
navigator.permissions?.query({name: 'notifications'}).then(s => { HW.notifQuery = s.state; kick(); }, () => {});

// A11: the same fields read in the main frame, a fresh same-origin iframe and a dedicated worker must agree.
function fp(w){ const n = w.navigator; return {userAgent: n.userAgent, platform: n.platform, languages: n.languages.join(','),
  hardwareConcurrency: n.hardwareConcurrency, timeZone: new w.Intl.DateTimeFormat().resolvedOptions().timeZone}; }
let CTX = null;   // null until the worker has answered
function crossContext(){
  const main = fp(window), f = document.createElement('iframe'); f.style.display = 'none'; document.body.appendChild(f);
  const iframe = fp(f.contentWindow); f.remove();
  const done = worker => { CTX = {main, iframe, worker, diff: Object.keys(main).filter(k => iframe[k] !== main[k] ||
    !worker || worker[k] !== main[k])}; kick(); };
  try { const w = new Worker(URL.createObjectURL(new Blob([`postMessage((${fp})(self))`], {type: 'text/javascript'})));
    w.onmessage = e => { w.terminate(); done(e.data); }; w.onerror = () => done(null); } catch { done(null); }
}

// B3: wrap DOM APIs a driver reads and look at the caller's stack. A frame not from this origin (`<anonymous>:1:N` from
// a main-world CDP evaluate, `__playwright_evaluation_script__`, `pptr:…`) is foreign. Calls from an isolated world
// (where abx evaluates) never reach these main-world wrappers.
const B3 = {hooked: 0, foreign: 0, samples: []};
const foreign = stack => stack.split('\n').slice(1).filter(f => /__playwright|__puppeteer|pptr:/.test(f) ||
  [...f.matchAll(/([^\s()]+):\d+:\d+/g)].some(m => !m[1].startsWith(location.origin + '/')));
function hook(obj, name, getter){
  const d = Object.getOwnPropertyDescriptor(obj, name), orig = d && (getter ? d.get : d.value);
  if (typeof orig !== 'function') return;
  const wrapped = function(...a){
    const lim = Error.stackTraceLimit; Error.stackTraceLimit = 50; const bad = foreign(new Error().stack);
    Error.stackTraceLimit = lim;
    if (bad.length) { B3.foreign++; if (B3.samples.length < 5) B3.samples.push(name + ': ' + bad.join(' | ')); kick(); }
    return orig.apply(this, a); };
  Object.defineProperty(obj, name, getter ? {...d, get: wrapped} : {...d, value: wrapped}); B3.hooked++;
}
['querySelector', 'querySelectorAll', 'getElementById', 'elementFromPoint'].forEach(n => hook(Document.prototype, n));
['title', 'readyState'].forEach(n => hook(Document.prototype, n, true));
['querySelector', 'querySelectorAll', 'getAttribute', 'getBoundingClientRect'].forEach(n => hook(Element.prototype, n));
hook(HTMLElement.prototype, 'innerText', true); hook(Node.prototype, 'textContent', true); hook(window, 'getComputedStyle');

function fields(){ const o = {}; document.querySelectorAll('input[id],textarea[id],select[id]').forEach(e => o[e.id] = e.value); return o; }
function sdiv(){ const d = document.getElementById('sdiv'); return d ? d.scrollTop : null; }

let last = '', lastPost = 0;
function build(){
  const cdp=cdpProbe(), leg=legacyProbe(); sticky.cdp ||= cdp; sticky.legacy ||= leg;
  let brands=null; try{ brands=(navigator.userAgentData?.brands||[]).map(b=>b.brand).join('|') }catch{}
  return {tag, t:Math.round(performance.now()), webdriver:navigator.webdriver, webdriverGetterNative:/\[native code\]/.test(Function.prototype.toString.call(Object.getOwnPropertyDescriptor(Navigator.prototype,'webdriver').get)),
    cdpNow:cdp, cdpEver:sticky.cdp, legacyEver:sticky.legacy, untrustedInput:sticky.untrusted,
    globals:Object.keys(window).filter(k=>/^cdc_|^\$cdc|__pw|__playwright|__puppeteer|__nightmare|_selenium|__webdriver|domAutomation/i.test(k)),
    ua:navigator.userAgent.includes('Headless'), vis:document.visibilityState, focus:document.hasFocus(), inputs:sticky.inputs, inputHidden:sticky.inputHidden, inputUnfocused:sticky.inputUnfocused, brands, plugins:navigator.plugins.length, langs:navigator.languages.join(','), outer:[outerWidth,outerHeight], ev:events.join('').slice(-60),
    // abx additions
    pid, page: location.pathname, wall: Date.now(), inner: [innerWidth, innerHeight], scrollY: Math.round(scrollY),
    sdivTop: sdiv(), fields: fields(), x: X, hw: HW, ctx: CTX, b3: B3, up: window.UP || null};  // up: upload.html (#8)
}
function show(r){ const o = document.getElementById('out'); if (!o) return;
  o.textContent = JSON.stringify({webdriver:r.webdriver, cdpEver:r.cdpEver, untrustedInput:r.untrustedInput, inputs:r.inputs, clicks:X.clicks.length, keys:X.keys.length}); }
function post(force){
  const r = build(); show(r);
  const key = JSON.stringify({...r, t: 0, wall: 0, focus: 0});
  if (!force && key === last && Date.now() - lastPost < 5000) return;
  last = key; lastPost = Date.now();
  fetch('/log', {method:'POST', body: JSON.stringify(r), keepalive: true}).catch(() => {});
}
let timer = null;
function kick(){ if (!timer) timer = setTimeout(() => { timer = null; post(false); }, 150); }
addEventListener('pagehide', () => { try { navigator.sendBeacon('/log', JSON.stringify(build())); } catch {} });
setInterval(() => post(false), 1000);
const start = () => { crossContext(); post(true); };
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
