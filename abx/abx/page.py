"""One attached tab: snapshot formatting, isolated-world eval, guarded pointer/keyboard input, settle."""
import asyncio
import base64
import random
import re
import time
from contextlib import suppress
from itertools import accumulate, count, groupby, takewhile

from . import human
from .cdp import SESSION_GONE, CDPError

INTERACTIVE = {"link", "button", "textbox", "searchbox", "combobox", "checkbox", "radio", "menuitem", "menuitemcheckbox",
               "menuitemradio", "tab", "option", "listbox", "switch", "slider", "spinbutton", "gridcell", "treeitem",
               "DisclosureTriangle"}
NEVER_LISTED = {"InlineTextBox", "RootWebArea"}
DIALOGS = {"dialog", "alertdialog"}
BEHIND_NOTE = "--- (dialog open: the rest of the page is behind it) ---"
BLOCK_TITLES = re.compile(r"Just a moment\.\.\.|Attention Required! \| Cloudflare|"
                          r"Access denied(?: \| .* used Cloudflare to restrict access)?|"
                          r"Access to this page has been denied\.?|Pardon Our Interruption", re.I)
VENDORS = re.compile(r"challenges\.cloudflare\.com|google\.com/recaptcha|recaptcha\.net|hcaptcha\.com|"
                     r"captcha-delivery\.com|px-cdn|perimeterx")
FRAMES_JS = ("[...document.querySelectorAll('iframe')].map(f => { const r = f.getBoundingClientRect();"
             " return {src: f.src, width: r.width, height: r.height}; })")
# settle's poll: [href, visible-text length (-1 without a body, as before), readyState, 32-bit hash of the visible text].
# The hash stands in for the text, so the whole text is not sent every poll.
SETTLE_JS = ("(t => { let h = 0; for (let i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) | 0;"
             " return [location.href, document.body ? t.length : -1, document.readyState, h]; })"
             "(document.body ? document.body.innerText : '')")
# What `text` prints and `wait --text` matches in one document (#167): the body's innerText, then the text of each open
# shadow root, nested ones too, which innerText leaves out. In a shadow root an element with a box gives its innerText
# (a block on its own line; an <svg> has none), a display:contents one (a <slot>, a wrapper) its children's text, a text
# node with a box its text; anything without a box (<style>, a hidden host's content, a filled slot's fallback) gives
# nothing.
TEXT_JS = """(() => {
  const range = document.createRange(), out = [document.body ? document.body.innerText : ''];
  const text = nodes => [...nodes].map(n => {
    if (n.nodeType === 3) {
      range.selectNodeContents(n);
      return range.getClientRects().length ? n.data.replace(/\\s+/g, ' ') : '';
    }
    if (n.nodeType !== 1) return '';
    const display = getComputedStyle(n).display;
    if (!n.checkVisibility()) return display === 'contents' ? text(n.childNodes) : '';
    const t = n.innerText ?? '';
    return display.startsWith('inline') ? t : '\\n' + t + '\\n';
  }).join('');
  const visit = root => root.querySelectorAll('*').forEach(el => {
    if (el.shadowRoot) {
      out.push(text(el.shadowRoot.childNodes).trim());
      visit(el.shadowRoot);
    }
  });
  visit(document);
  return out.filter(Boolean).join('\\n');
})()"""
# The elements in one document that may hold a frame (#301): each <iframe>, <frame>, <object> and <embed> in it or an
# open shadow root. Their AX role does not tell: an ARIA role on one replaces it (region, application, ...), and an
# <object> or <embed> is PluginObject or EmbeddedObject. One inside a closed shadow root is out of page script's reach.
# Left out: the <embed> in which Chrome's PDF viewer shows the PDF itself, a frame abx has never attached to (#364),
# until the owner rules on that attach (#393).
OWNERS_JS = """(function owners(root) {
  return [...root.querySelectorAll('iframe, frame, object, embed:not([type="application/x-google-chrome-pdf"])'),
    ...[...root.querySelectorAll('*')].flatMap(e => e.shadowRoot ? owners(e.shadowRoot) : [])];
})(document)"""
# The page's frames as `text` and `wait --text` check them before listing any (#167): one character per rendered
# OWNERS_JS element that holds a frame TEXT_JS may read text in (AX leaves hidden ones out, so `snapshot` never lists
# them), "1" while its document is readable from here (same origin, or the initial about:blank) and "0" once it is not
# (a cross-site page committed and may have moved out of process). An <object> that shows an image holds no frame: its
# contentWindow is null. An SVG is a frame whose document has no body, so TEXT_JS reads nothing in it: one in an
# element with an image `type`, or one getSVGDocument() returns (same origin), does not count. An <embed> has no
# contentWindow, so one counts only while the document has more child frames (window.length, which leaves out frames
# in shadow roots) than its <iframe>, <frame> and <object> elements hold. Empty: nothing to list, short of a frame
# inside a closed shadow root or held by an <embed> inside an open one.
FRAMES_SEEN_JS = OWNERS_JS + """.filter(f => f.checkVisibility({visibilityProperty: true})
    && !f.type?.startsWith('image/') && !f.getSVGDocument?.()
    && (f.localName !== 'embed'
      ? f.contentWindow
      : window.length > [...document.querySelectorAll('iframe, frame, object')].filter(o => o.contentWindow).length))
  .map(f => f.contentDocument ? 1 : 0).join('')"""
# Called with an attribute's name (`aria-rowcount`, #354): the deepest node in one document that
# holds every element with that attribute, in it or an open shadow root (a shadow root's host holds it), or undefined
# when there is none. DOM.describeNode of that node reads their values.
# It reads parentNode and shadowRoot through the prototypes' getters. A <form> answers to its controls' names ahead of
# its own properties: with a control named parentNode, form.parentNode is that control, and the climb never ends.
HOLDER_JS = """(attr => {
  const {get: parent} = Object.getOwnPropertyDescriptor(Node.prototype, 'parentNode');
  const {get: shadow} = Object.getOwnPropertyDescriptor(Element.prototype, 'shadowRoot');
  const up = n => parent.call(n) || (n instanceof ShadowRoot ? n.host : null);
  const holds = (top, n) => { for (; n; n = up(n)) if (n === top) return true; return false; };
  const all = (function marked(root) {
    return [...root.querySelectorAll(`[${attr}]`),
      ...[...root.querySelectorAll('*')].map(e => shadow.call(e)).filter(Boolean).flatMap(marked)];
  })(document);
  return all.reduce((top, e) => { while (!holds(top, e)) top = up(top); return top; }, all[0]);
})"""

# Run on the element, or with `text` true on a text node (a StaticText ref): its box is the text's, its style its
# parent element's. Returns '' when it may be clicked, else why not. `fileOk` (upload): a file input's own opacity does
# not count (the usual upload widget is an opacity:0 <input type=file> laid over a styled button); its ancestors' does.
# Nor does a checkbox's or radio's when something shown in its parent is drawn under it (#180: MUI and Ant Design lay
# an opacity:0 input over the box they draw); over nothing it is still hidden.
STYLE_JS = """function (text, fileOk) {
  if (this.nodeType !== 1 && !(text && this.nodeType === 3)) return 'not an element';
  const el = this.nodeType === 3 ? this.parentElement || this.getRootNode().host : this;
  if (!this.isConnected || !el) return 'detached';
  const g = document.createRange();
  g.selectNodeContents(this);
  const r = el === this ? this.getBoundingClientRect() : g.getBoundingClientRect(), s = getComputedStyle(el);
  const under = d => { const b = d.getBoundingClientRect();
    return d !== el && Math.min(r.right, b.right) - Math.max(r.left, b.left) >= 4
      && Math.min(r.bottom, b.bottom) - Math.max(r.top, b.top) >= 4
      && d.checkVisibility({opacityProperty: true, visibilityProperty: true}); };
  const thru = fileOk && el.type === 'file'
    || el.matches('input[type=checkbox], input[type=radio]') && [...el.parentNode.querySelectorAll('*')].some(under);
  const own = thru ? el.parentElement || el.getRootNode().host : el;
  let o = 1;
  for (let e = own; e && e.nodeType === 1; e = e.parentElement || e.getRootNode().host) o *= +getComputedStyle(e).opacity;
  return r.width < 4 || r.height < 4 || s.visibility === 'hidden' || o <= 0.1 ? 'hidden' : '';
}"""
# Run on a ref's node: the node a person presses for it instead, or null for the node itself (#180). A checkbox or
# radio a person cannot press itself (STYLE_JS calls it hidden, or it is clipped or lets the pointer through: Tailwind's
# sr-only, Bootstrap's btn-check) gives its first shown <label> that holds no other control: a press on a link in the
# label would follow the link. A hidden <input> is no control (Rails' check_box writes one in the label). Any other
# element whose own box has no area (an inline or display:contents link around a floated or positioned child, a block
# link around a float) gives its first descendant at least 4x4, element or text (blank text is skipped: a press on a
# space would land on whatever holds the link). A disabled control gives null, so the guard judges the control itself
# (#277): a press on its label would tick nothing. A label or descendant counts only when no clip, clip-path, mask or
# filter sits on it or around it, and the ancestors leave at least 4x4 of it: overflow hidden|clip cuts it to that
# ancestor's box, and a scroller (overflow auto|scroll) can wheel any of it into its own box. A link that hides its
# content (height:0;overflow:hidden, clip-path:inset(50%), filter:opacity(0)) is a honeypot, so it gives null and is
# refused as hidden (#180 RV1, RV2-1, R4V-1).
TARGET_JS = """function () {
  const hidden = %s, g = document.createRange();
  const through = (lo, hi, ov, a, b) => /auto|scroll/.test(ov) ? (hi - lo >= 4 ? [a, b] : [lo, hi])
    : /hidden|clip/.test(ov) ? [Math.max(lo, a), Math.min(hi, b)] : [lo, hi];
  const shown = n => {
    g.selectNodeContents(n);
    let {left: l, top: t, right: r, bottom: b} = (n.nodeType === 1 ? n : g).getBoundingClientRect();
    for (let e = n.nodeType === 1 ? n : n.parentElement || n.getRootNode().host; e;
         e = e.parentElement || e.getRootNode().host) {
      const s = getComputedStyle(e), c = e.getBoundingClientRect();
      if (s.clip !== 'auto' || s.clipPath !== 'none' || s.maskImage !== 'none' || s.filter !== 'none') return false;
      [l, r] = through(l, r, s.overflowX, c.left, c.right);
      [t, b] = through(t, b, s.overflowY, c.top, c.bottom);
    }
    return r - l >= 4 && b - t >= 4;
  };
  if (this.nodeType !== 1 || this.matches(':disabled')) return null;
  if (this.matches('input[type=checkbox], input[type=radio]')) {
    const s = getComputedStyle(this);
    if (!hidden.call(this) && s.clip === 'auto' && s.clipPath === 'none' && s.pointerEvents !== 'none') return null;
    return [...this.labels].find(l => !hidden.call(l) && shown(l) && [...l.querySelectorAll(
      'a[href], button, input:not([type=hidden]), select, textarea')].every(c => c === this)) || null;
  }
  const r = this.getBoundingClientRect();
  if (r.width && r.height) return null;
  const w = document.createTreeWalker(this, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) if ((n.nodeType === 1 || n.data.trim()) && shown(n)) return n;
  return null;
}""" % STYLE_JS
# Run on the element: '' unless the page made it unreachable — inside an `inert` subtree, or outside an open modal
# (showModal() dialog, :modal). Hit-testing cannot see a modal: DOM.getNodeForLocation does not report its ::backdrop
# as a cover (#42, #124). A modal under another is blocked too: elementFromPoint at its centre lands on the top modal
# (or its ::backdrop), so only modals whose centre hits themselves count, and the element must be inside each of those.
BLOCKED_JS = """function () {
  const inside = (n, m) => { for (let e = n; e; e = e.parentNode || e.host) if (e === m) return true; return false; };
  const live = m => { const r = m.getBoundingClientRect();
                      return inside(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2), m); };
  for (let e = this; e; e = e.parentNode || e.host) if (e.inert) return 'inert';
  const m = [...document.querySelectorAll(':modal')].find(m => !inside(this, m) && live(m));
  if (!m) return '';
  const name = (m.getAttribute('aria-label') || document.getElementById(m.getAttribute('aria-labelledby'))?.textContent
                || m.querySelector('h1,h2,h3,h4,h5,h6')?.textContent || '').split(/\\s+/).join(' ').trim();
  return 'covered by ' + m.localName + (name ? ` "${name.slice(0, 60)}"` : '');
}"""
DISABLED_JS = "function () { return this.matches?.(':disabled') ? 'disabled' : ''; }"
# Run on the element: its nearest scrolling ancestor (crossing shadow roots), or null; with `own`, the element itself
# counts (a hit-tested node may be a shadow root or text, which do not).
SCROLL_BOX_JS = """function (own) {
  for (let c = own && this.nodeType === 1 ? this : this.parentElement || this.getRootNode().host;
       c && c !== document.body && c !== document.documentElement; c = c.parentElement || c.getRootNode().host) {
    const s = getComputedStyle(c);
    if (/auto|scroll/.test(s.overflowY) && c.scrollHeight > c.clientHeight) return c;
  }
  return null;
}"""
# Run on the element: rect of SCROLL_BOX_JS's container, or null.
SCROLLER_JS = """function (own) {
  const c = (%s).call(this, own);
  if (!c) return null;
  const r = c.getBoundingClientRect();
  return [r.x, r.y, r.width, r.height];
}""" % SCROLL_BOX_JS
# Run on the node hit where `hover` left the pointer, for `scroll` (#288): why a wheel there is not for a pane the
# agent pointed at, else ''. 'page': it scrolls the page itself (no SCROLL_BOX_JS container around the node, the node
# included). 'focused': that container holds a focused number field (open shadow roots crossed), which the wheel can
# carry under the pointer, and Chrome steps it instead of scrolling. No other focused element takes the wheel, a clicked
# result button included (evidence/issues/288-scroll-keep-pointer/rf2-coder/wheel-kinds.txt).
OFF_PANE_JS = """function () {
  const box = (%s).call(this, true);
  if (!box) return 'page';
  let a = document.activeElement;
  while (a?.shadowRoot?.activeElement) a = a.shadowRoot.activeElement;
  if (!a?.matches('input[type=number]')) return '';
  for (let e = a.parentNode; e; e = e.parentNode || e.host) if (e === box) return 'focused';
  return '';
}""" % SCROLL_BOX_JS
# Run on the node hit at a point the pointer may wheel from (#287), with the act's target (or the <iframe> holding it):
# 'focused' inside a focused element that does not hold the target (open shadow roots crossed: a focused number field
# steps its value on a wheel over it; a focused <main> the target is in does not), else the rect of the scroll
# container a wheel there moves, the node included (SCROLLER_JS), or null for the page.
WHEEL_JS = """function (t) {
  let a = document.activeElement;
  while (a?.shadowRoot?.activeElement) a = a.shadowRoot.activeElement;
  const holds = e => { for (; e; e = e.parentNode || e.host) if (e === a) return true; return false; };
  return a !== document.body && holds(this) && !holds(t) ? 'focused' : (%s).call(this, true);
}""" % SCROLLER_JS
# Run on the element: rect of its nearest ancestor (crossing shadow roots) that scrolls sideways and carries it, or
# null. Only its containing-block chain counts: an absolute box skips static ancestors and a fixed one escapes them
# all, so a menu that escapes a strip, which neither clips nor scrolls it, is not swiped at.
STRIP_JS = """function () {
  let pos = this.nodeType === 1 ? getComputedStyle(this).position : 'static';
  for (let c = this.parentElement || this.getRootNode().host; c && pos !== 'fixed' && c !== document.body
       && c !== document.documentElement; c = c.parentElement || c.getRootNode().host) {
    const s = getComputedStyle(c);
    if (pos === 'absolute' && s.position === 'static') continue;
    pos = s.position;
    if (/auto|scroll/.test(s.overflowX) && c.scrollWidth > c.clientWidth) {
      const r = c.getBoundingClientRect();
      return [r.x, r.y, r.width, r.height];
    }
  }
  return null;
}"""
# Run on the element or a text node: [x, y, w, h, wheel] of each ancestor that clips it (overflow not visible on either
# axis), innermost first: its padding box less scrollbars in rendered px, and whether it scrolls vertically (a wheel
# can bring its content into view). The client box is scaled by the ancestor's rendered size over its layout size
# (getBoundingClientRect over offsetWidth/offsetHeight), which carries any scale or zoom on it or around it. An ancestor
# that is rotated, skewed or mirrored (a negative scale, rotateY(180deg)), or sits inside one, or has no layout size
# (an <svg>) gives its bounding rect instead, which holds all it shows. An axis whose overflow stays `visible` (beside
# `clip` on the other, CSS Overflow 3) clips nothing: it spans -1e9..1e9, wider than any layout. Only ancestors on the
# containing-block chain clip: an absolute box skips static ones, a fixed box escapes them all. The walk follows the
# flat tree (slots, shadow hosts) and stops at <body>. An ancestor with no client area (inline, display:contents, an SVG
# element inside an <svg>) clips nothing.
CLIPS_JS = """function () {
  const up = n => n.assignedSlot || n.parentElement || n.getRootNode().host, out = [];
  const tilted = e => {
    for (; e; e = up(e)) {
      const t = getComputedStyle(e), m = new DOMMatrix(t.transform === 'none' ? undefined : t.transform);
      if (t.rotate !== 'none' || m.b || m.c || m.a < 0 || m.d < 0 || /-/.test(t.scale)) return true;
    }
    return false;
  };
  let pos = this.nodeType === 1 ? getComputedStyle(this).position : 'static';
  for (let c = up(this); c && pos !== 'fixed' && c !== document.body && c !== document.documentElement; c = up(c)) {
    const s = getComputedStyle(c);
    if (pos === 'absolute' && s.position === 'static') continue;
    pos = s.position;
    if (s.overflowX === 'visible' && s.overflowY === 'visible' || !c.clientWidth && !c.clientHeight) continue;
    const r = c.getBoundingClientRect(), kx = r.width / c.offsetWidth, ky = r.height / c.offsetHeight;
    const [x, y, w, h] = kx && ky && !tilted(c)
      ? [r.x + c.clientLeft * kx, r.y + c.clientTop * ky, c.clientWidth * kx, c.clientHeight * ky]
      : [r.x, r.y, r.width, r.height];
    const clipX = s.overflowX !== 'visible', clipY = s.overflowY !== 'visible';
    out.push([clipX ? x : -1e9, clipY ? y : -1e9, clipX ? w : 2e9, clipY ? h : 2e9,
              /auto|scroll/.test(s.overflowY) && c.scrollHeight > c.clientHeight]);
  }
  return out;
}"""
# Run on an <iframe>: its content box (where the frame's viewport sits) in its own frame's viewport; null if it or an
# element around it is scaled, rotated or skewed, since the frame's points would then not map by an offset alone.
FRAME_BOX_JS = """function () {
  for (let e = this; e && e.nodeType === 1; e = e.parentElement || e.getRootNode().host) {
    const t = getComputedStyle(e), m = new DOMMatrix(t.transform === 'none' ? undefined : t.transform);
    if (t.scale !== 'none' || t.rotate !== 'none' || m.a !== 1 || m.b || m.c || m.d !== 1) return null;
  }
  const s = getComputedStyle(this), r = this.getBoundingClientRect(), px = k => parseFloat(s['padding' + k]);
  if (Math.abs(r.width - this.offsetWidth) > 1 || Math.abs(r.height - this.offsetHeight) > 1) return null;  // zoom
  return [r.x + this.clientLeft + px('Left'), r.y + this.clientTop + px('Top'),
          this.clientWidth - px('Left') - px('Right'), this.clientHeight - px('Top') - px('Bottom')];
}"""
# Run on the element with the node hit at the click point: '' if the hit is the element or inside it (any shadow tree).
# The hit is never a text node: for a text node (a StaticText ref) a hit on its parent (element or shadow root) counts.
# `fileOk` (upload): a hit inside a file input counts too when the element is not itself one (a person clicking the
# button under a see-through file input opens that input's chooser); a file input under another one is covered, and so
# is a <label> (or its text) under a file input that is not the label's own (#8 R1-2: the file would go elsewhere).
COVER_JS = """function (h, fileOk) {
  if (this.nodeType === 3 && h === this.parentNode) return '';
  const el = this.nodeType === 3 ? this.parentElement || this.getRootNode().host : this;
  const own = el?.closest?.('label')?.control, over = fileOk && this.type !== 'file';
  for (let e = h; e; e = e.parentNode || e.host)
    if (e === this || over && e.type === 'file' && (!own || e === own)) return '';
  return 'covered by ' + h.nodeName.toLowerCase();
}"""
# Run on the node hit at a refused click point: true if its box covers this frame's whole viewport (a backdrop), the
# scrollbar excluded (clientWidth, not innerWidth: r3 F3), with 1 px slack. In quirks mode scrollingElement is <body>.
SPANS_JS = """function () {
  if (!this.getBoundingClientRect) return false;
  const r = this.getBoundingClientRect(), v = document.scrollingElement || document.documentElement;
  return r.left <= 1 && r.top <= 1 && r.right >= v.clientWidth - 1 && r.bottom >= v.clientHeight - 1;
}"""
# Run on an element or text node: '' unless a person cannot see it (visibility hidden, or nearly transparent with its
# ancestors). STYLE_JS without its size rule: a dialog's wrapper may be 0x0 by design.
SEEN_JS = """function () {
  const el = this.nodeType === 1 ? this : this.parentElement;
  if (!el) return 'detached';
  let o = 1;
  for (let e = el; e && e.nodeType === 1; e = e.parentElement || e.getRootNode().host) o *= +getComputedStyle(e).opacity;
  return getComputedStyle(el).visibility === 'hidden' || o <= 0.1 ? 'hidden' : '';
}"""

# Run on a <select>: its options as [label, unavailable] and the selected index, or why it is not a dropdown.
# Unavailable: :disabled (also inside <optgroup disabled>, where option.disabled is false) or hidden (a honeypot risk).
SELECT_JS = """function () {
  if (this.tagName !== 'SELECT') return 'not a <select>';
  if (this.multiple || this.size > 1) return 'a list box, not a dropdown: click the option instead';
  if (this.matches(':disabled')) return 'disabled';
  const options = [...this.options].map(o => [o.label, o.matches(':disabled') || o.hidden
    || getComputedStyle(o).display === 'none']);
  return {options, selected: this.selectedIndex};
}"""
# The selected index, or null once a change handler has replaced the select (re-render) without choosing `want`.
SELECTED_JS = "function (want) { return this.isConnected || this.selectedIndex === want ? this.selectedIndex : null; }"

# Run on a node `type` would click (#164): why a native control cannot take typed text (a disabled or read-only field,
# a button, link, checkbox, select...), else ''. Any other node may be a widget that focuses a field when clicked; a
# <button role=combobox> is a custom select's trigger, whose type-ahead takes keys.
NO_TEXT_JS = """function () {
  if (!this.matches?.('input, textarea, select, button, a[href]')
      || this.matches(':read-write, button[role=combobox]:enabled')) return '';
  if (this.matches(':disabled')) return 'disabled ' + this.localName;
  if (this.readOnly) return 'read-only ' + this.localName;
  return this.localName === 'a' ? 'link' : this.localName === 'input' ? this.type : this.localName;
}"""
# Run on a node `type` would click: true for a date or time <input>, whose keys fill its parts from the one focused.
DATE_FIELD_JS = """function () {
  return this.localName === 'input' && ['date', 'time', 'month', 'week', 'datetime-local'].includes(this.type);
}"""
# Run on a node a pointer goes to: true for a range <input>, whose thumb Chrome moves to a press anywhere else on it.
RANGE_JS = "function () { return this.localName === 'input' && this.type === 'range'; }"
# Run on a `drag` source (#347): true when it or an ancestor in the flat tree is an HTML5 drag source, as
# draggable=true makes one (Chrome's user-agent style gives it `-webkit-user-drag: element`).
HTML5_DRAG_JS = """function () {
  for (let n = this; n; n = n.assignedSlot || n.parentElement || n.getRootNode().host)
    if (n.nodeType === 1 && getComputedStyle(n).webkitUserDrag === 'element') return true;
  return false;
}"""
# Evaluated in the drag source's document before the press, then DRAG_TAKEN_JS after the release: whether the page got a
# pointercancel in between, as it does when Chrome starts its own drag of a link, an image or selected text under the
# pointer; the page then gets no pointerup (evidence/issues/347-pointer-drag/r1-coder/spike/spike.txt). The listener and
# the flag live in the abx world.
DRAG_WATCH_JS = ("window.abxTaken = false; "
                 "window.abxWatch ??= addEventListener('pointercancel', () => { window.abxTaken = true; }, true) ?? 1")
DRAG_TAKEN_JS = "window.abxTaken"
# Run on the clicked node: where keys would go in its document, if not somewhere that may take them: 'body' when
# nothing editable has focus (page shortcuts listen there), the role of a custom control a key would activate, else
# NO_TEXT_JS's reason for the focused element, open shadow roots crossed.
FOCUS_JS = """function () {
  const doc = this.ownerDocument;
  let el = doc.activeElement;
  while (el?.shadowRoot?.activeElement) el = el.shadowRoot.activeElement;
  if (!el || el === doc.body || el === doc.documentElement) return el?.isContentEditable ? '' : 'body';
  if (el.matches(':read-write')) return '';
  const role = el.getAttribute('role')?.trim().split(/\\s+/)[0];
  return ['button', 'checkbox', 'link', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'radio', 'switch', 'tab']
    .includes(role) ? role : (%s).call(el);
}""" % NO_TEXT_JS
# Run on the clicked node once FOCUS_JS passes: the chord that puts the caret after the text the focused field holds
# (the click may have put it anywhere inside), '' when it holds none. A one-line field, or any combobox, gets
# Cmd+Right, Cmd+Left when its CSS direction is rtl: a combobox may take ArrowDown, with any modifier, to pick a
# suggestion, and Chrome moves to the line's visual end. Date/time inputs get none: an arrow changes their value.
END_KEY_JS = """function () {
  let el = this.ownerDocument.activeElement;
  while (el?.shadowRoot?.activeElement) el = el.shadowRoot.activeElement;
  if (!el?.matches(':read-write')) return '';
  const line = el.localName === 'input';
  if (line && !['text', 'search', 'url', 'tel', 'email', 'password', 'number'].includes(el.type)) return '';
  if (!(line || el.localName === 'textarea' ? el.value : el.textContent)) return '';
  if (!line && el.getAttribute('role') !== 'combobox') return 'Meta+ArrowDown';
  return getComputedStyle(el).direction === 'rtl' ? 'Meta+ArrowLeft' : 'Meta+ArrowRight';
}"""
# Run on the clicked node once the caret is where the text will go: the focused editor's (contenteditable) text when
# its caret sits in a contenteditable=false part, such as a mention chip the click landed on, else null. Chrome inserts
# no key there, though a page may insert the keys itself (#228). The editor's own root reports the caret: the document
# reports a caret inside a shadow root as the host's position.
CHIP_CARET_JS = """function () {
  let el = this.ownerDocument.activeElement;
  while (el?.shadowRoot?.activeElement) el = el.shadowRoot.activeElement;
  if (!el?.isContentEditable) return null;
  const at = el.getRootNode().getSelection()?.anchorNode;
  const holder = at?.nodeType === 1 ? at : at?.parentElement;
  return holder && !holder.isContentEditable ? el.textContent : null;
}"""


def _name(node, field="name"):
    return " ".join(str(node.get(field, {}).get("value", "")).split())


def _url(node):
    return next((p["value"].get("value") for p in node.get("properties", []) if p["name"] == "url"), None)


def _attrs(node, name, stop=None):
    """(node, value) of `node` and each element below it that has attribute `name`, in its DOM.describeNode tree,
    shadow roots included, in order. An element below `node` that has attribute `stop` is skipped, and all below it."""
    attrs = node.get("attributes", [])
    if (value := dict(zip(attrs[::2], attrs[1::2])).get(name)) is not None:
        yield node, value
    for child in node.get("shadowRoots", []) + node.get("children", []):
        if stop not in child.get("attributes", [])[::2]:
            yield from _attrs(child, name, stop)


def _parts(node, name, value):
    """Backend ids of the elements below `node` whose attribute `name` is `value` in its DOM.describeNode tree, shadow
    roots included, in order. Never `node`: the page sets its attributes, as <input type=range id=thumb> (#346)."""
    for child in node.get("shadowRoots", []) + node.get("children", []):
        yield from (n["backendNodeId"] for n, v in _attrs(child, name) if v == value)


def _overlap(box, within):
    """The part of `box` inside `within` (each x, y, w, h), else `box` when they share no area."""
    x, y = max(box[0], within[0]), max(box[1], within[1])
    right, bottom = min(box[0] + box[2], within[0] + within[2]), min(box[1] + box[3], within[1] + within[3])
    return (x, y, right - x, bottom - y) if x < right and y < bottom else box


def _outside(box, cut):
    """The largest part of `box` above, below, left or right of `cut` (each x, y, w, h), else None when `cut` covers
    all of it."""
    x0, y0, x1, y1 = box[0], box[1], box[0] + box[2], box[1] + box[3]
    c0, d0, c1, d1 = cut[0], cut[1], cut[0] + cut[2], cut[1] + cut[3]
    parts = [(x0, y0, x1, min(y1, d0)), (x0, max(y0, d1), x1, y1), (x0, y0, min(x1, c0), y1), (max(x0, c1), y0, x1, y1)]
    left, top, right, bottom = max(parts, key=lambda p: max(p[2] - p[0], 0) * max(p[3] - p[1], 0))
    return (left, top, right - left, bottom - top) if left < right and top < bottom else None


def _shown(box, clips, strip=None):
    """`box` ([x, y, w, h]) cut to what `clips` (`Tab.cuts`) show on the axes no wheel can change: every clip's width,
    and the height of each clip inside the innermost one a wheel scrolls. Those move with the element; the wheel moves
    it past that one and the clips around it. With a `strip` around the element (`Tab.strip`), a width the clips show
    none of stays whole: that strip is wheeled sideways to it (#182). None when nothing is left."""
    x0, y0, x1, y1 = box[0], box[1], box[0] + box[2], box[1] + box[3]
    for cx, cy, cw, ch, _ in clips:
        x0, x1 = max(x0, cx), min(x1, cx + cw)
    if strip and x1 <= x0:
        x0, x1 = box[0], box[0] + box[2]
    for cx, cy, cw, ch, _ in takewhile(lambda r: not r[4], clips):
        y0, y1 = max(y0, cy), min(y1, cy + ch)
    return (x0, y0, x1 - x0, y1 - y0) if x1 > x0 and y1 > y0 else None


def iframe_line(node, sub):
    """The line a frame's content goes under in `snapshot` and `text`: `node` is its <iframe>'s AX node, `sub` the
    frame's own AX nodes."""
    return f'- iframe "{_name(node)}" -> {_url(sub[0])}'


STATES = ("checked", "selected", "pressed", "expanded", "disabled", "readonly", "required", "invalid",
          "focused")  # in this order, when set
VALUE_CUT = 100
GRIDS = {"grid", "treegrid", "table"}


def _props(node):
    return {p["name"]: p["value"].get("value") for p in node.get("properties", [])}


def _extra(node, *more):
    """' = "value" (checked, focused)' for a line: the AX value (whitespace collapsed, cut at VALUE_CUT chars; Chrome
    masks passwords) and the states that are set, then each of `more` that is set. Checked/pressed are tristate strings:
    "mixed" prints as itself."""
    out = ""
    if value := _name(node, "value"):
        out = f' = "{value[:VALUE_CUT]}…"' if len(value) > VALUE_CUT else f' = "{value}"'
    props = _props(node)
    states = ["mixed" if props.get(s) == "mixed" else s for s in STATES if props.get(s) in (True, "true", "mixed")]
    states += [m for m in more if m]
    return out + (f' ({", ".join(states)})' if states else "")


WAIT_STATES = {"enabled": ("disabled", (None, False, "false")), "disabled": ("disabled", (True, "true")),
               "expanded": ("expanded", (True, "true")), "collapsed": ("expanded", (False, "false")),
               "checked": ("checked", (True, "true")), "unchecked": ("checked", (False, "false"))}


def in_state(node, state):
    """Whether AX `node` is in `state`, a WAIT_STATES key: its AX property has one of the values listed there (#349).
    Disabled, expanded and checked are set as `snapshot` prints them; enabled is not disabled; collapsed and unchecked
    need an expanded or checked state at all, so a plain button is neither, and a mixed checkbox is neither checked
    nor unchecked."""
    prop, values = WAIT_STATES[state]
    return _props(node).get(prop) in values


def node_line(node):
    """`role "name" = "value" (states)`: AX `node`'s `snapshot` line without its indent and ref."""
    return f'{node.get("role", {}).get("value", "")} "{_name(node)}"{_extra(node)}'


def _drawn(rowcount, indexes):
    """The rows a grid's line names (#354), from its aria-rowcount (-1: the page does not know the total) and the
    aria-rowindex values in it: the indexes as runs, `rows 1, 64-92 of 500`, or `500 rows` when none is a number.
    None when the count is no whole number from -1 up, or is -1 with no index."""
    if not re.fullmatch(r"-1|\d+", rowcount.strip()):
        return None
    total = int(rowcount)
    rows = sorted({int(i) for i in indexes if re.fullmatch(r"\d+", i.strip())} - {0})
    runs = [[i for _, i in run] for _, run in groupby(enumerate(rows), lambda p: p[1] - p[0])]
    shown = ", ".join(f"{run[0]}-{run[-1]}" if len(run) > 1 else f"{run[0]}" for run in runs)
    if not shown:
        return f"{total} rows" if total >= 0 else None
    return f"rows {shown} of {total if total >= 0 else 'unknown'}"


def _repeats(text, control):
    """Whether a StaticText inside the kept `control` node (None outside one) adds nothing to the control's line: the
    control has a value, which the text only draws (a date part's "01" for 1, an empty one's "mm"), its name already
    says it, or it has no letter or digit (a glyph such as "×" by an aria-label) (#178). An editor Chrome gives no
    control role keeps its text lines when its line cuts the value, so the text past the cut is still listed (#286)."""
    if control is None:
        return False
    value = _name(control, "value")
    drawn = value and (len(value) <= VALUE_CUT or control.get("role", {}).get("value") in INTERACTIVE)
    return bool(drawn or text in _name(control) or not re.search(r"\w", text))


def _rendered(node):
    return not node.get("ignored") and "backendDOMNodeId" in node


def _editing_host(node, inside):
    """Whether `node` is where an editor starts: a contenteditable element, a designMode document's body. Chrome marks
    it editable and focusable, and what is inside it editable; something focusable in there (a tabindex child) is both
    too, but the control it is listed under, `inside`, is editable (#286)."""
    props = _props(node)
    return bool(props.get("editable") and props.get("focusable")) and not (
        inside is not None and _props(inside).get("editable"))


def _modal(node):
    """AX `modal` property: true for aria-modal and showModal(), false for show(), drawers and plain role=dialog."""
    return any(p["name"] == "modal" and p["value"].get("value") for p in node.get("properties", []))


def _named_dialog(node):
    return node.get("role", {}).get("value") in DIALOGS and bool(_name(node))


def modal_ids(nodes, pick=_modal):
    """{backendDOMNodeId: its descendants' backendDOMNodeIds, in DOM order} of the rendered nodes `pick` keeps (AX-modal
    ones by default): what `Tab.on_screen` measures for `format_snapshot(on_screen=...)` and `describe_cover`."""
    by_id = {n["nodeId"]: n for n in nodes}

    def inside(node):
        for c in node.get("childIds", []):
            if (d := by_id.get(c)) is not None:
                if "backendDOMNodeId" in d:
                    yield d["backendDOMNodeId"]
                yield from inside(d)
    return {n["backendDOMNodeId"]: list(inside(n)) for n in nodes if _rendered(n) and pick(n)}


# The whole name must be the dismiss action: "Close account" or "Dismiss and delete" would run something else (#2 V1).
CLOSE = re.compile(r"(close|dismiss)( this| the)?( dialog| modal| pop-?up| window| banner| overlay| panel| message"
                   r"| notice| notification| alert| ad)?|no,? thanks|not now|maybe later|[×✕✖✗x]", re.I)


def describe_cover(nodes, hit, target, *, spans=False, shown=frozenset()):
    """What covers a refused click, as the snapshot names it: (`<role> "<name>"`, backend id of its close control or
    None), or None to keep main's `covered by <tag>`. `hit` is the node hit-tested at the click point, `target` the
    refused element (backend ids, this frame's AX `nodes`); `spans`: the hit node covers the viewport (a backdrop);
    `shown`: backend ids of named dialogs a person can see. Only what holds the hit point, or the one dialog the page
    declared modal, is named (design R0-R6: evidence/issues/2-name-covering-dialog/design.md):
    R0 the hit node holds the target (pointer-events:none target) or either has no AX node -> None;
    R1 its ancestors that do not hold the target, then the first of: R2 a dialog among them; R3 (spans) the one shown
    dialog inside the hit node; R4 a named, non-generic one among them; R5 (spans) the one shown AX-modal dialog that
    does not hold the target. R6 otherwise None."""
    by_id = {x["nodeId"]: x for x in nodes}
    by_backend = {x["backendDOMNodeId"]: x for x in nodes if "backendDOMNodeId" in x}
    if (h := by_backend.get(hit)) is None or (t := by_backend.get(target)) is None:
        return None

    def up(x):
        while x is not None:
            yield x
            x = by_id.get(x.get("parentId"))

    def down(x):
        yield x
        for c in x.get("childIds", []):
            if c in by_id:
                yield from down(by_id[c])

    def role(x):
        return x.get("role", {}).get("value", "")

    def one_shown_dialog(xs):
        ds = [x for x in xs if _rendered(x) and _named_dialog(x) and x["backendDOMNodeId"] in shown]
        return ds[0] if len(ds) == 1 else None

    holds_target = {x["nodeId"] for x in up(t)}
    if h["nodeId"] in holds_target:
        return None
    chain = list(takewhile(lambda x: x["nodeId"] not in holds_target, up(h)))
    named = [x for x in chain if _rendered(x) and _name(x)]
    box = (next((x for x in named if role(x) in DIALOGS), None)
           or (spans and one_shown_dialog(down(h)))
           or next((x for x in named if role(x) not in NEVER_LISTED | {"generic", "StaticText"}), None)
           or (spans and one_shown_dialog(x for x in nodes if _modal(x) and x["nodeId"] not in holds_target)))
    if not box:
        return None
    close = next((x["backendDOMNodeId"] for x in down(box)
                  if _rendered(x) and role(x) in ("button", "link") and CLOSE.fullmatch(_name(x))), None)
    name = _name(box)
    return f'{role(box)} "{name if len(name) <= 60 else name[:59] + "…"}"', close


def format_snapshot(nodes, url, title, *, all_nodes=False, max_chars=12000, find=None, on_screen=None, frames=None,
                    rows=None):
    """The outline. Modal dialogs (AX modal: aria-modal, showModal()) whose backend id is in `on_screen` (None: every
    one) are listed first, then BEHIND_NOTE, then the page, so the cap cannot cut them off (#3). A modal off screen (a
    closed drawer that keeps aria-modal) and non-modal dialogs keep their place in the page.
    With `find`, only lines whose role, name or value contains it (case-insensitive), plus their ancestors.
    `frames` = {(parent frame key, <iframe> backend id): (frame key, that frame's AX nodes)}; the page is key 0. A
    frame's content is listed under an `iframe` line, with refs `f<key>e<id>`; only the page's modals move first.
    `rows` = {backend id: (aria-rowcount, [aria-rowindex values in it])} of the page's elements (`Tab.rows`). A grid,
    treegrid or table of the page with one is listed, its states ending in the rows it has drawn (`_drawn`) (#354)."""
    frames, rows = frames or {}, rows or {}
    moved, listed = [], []  # (depth, role, name and value: what `find` reads, line)

    def walk(key, by_id, nid, depth, inside, out):
        node = by_id.get(nid)
        if node is None:
            return
        role, name = node.get("role", {}).get("value", ""), _name(node)
        if role not in INTERACTIVE | NEVER_LISTED and _editing_host(node, inside):
            role = "textbox"
        if (key, node.get("backendDOMNodeId")) in frames:
            sub_key, sub = frames[key, node["backendDOMNodeId"]]
            out.append((depth, "iframe", name, "  " * depth + iframe_line(node, sub)))
            n = len(out)
            walk(sub_key, {s["nodeId"]: s for s in sub}, sub[0]["nodeId"], depth + 1, None, out)
            if len(out) == n:  # nothing listed inside: no line for the frame either
                out.pop()
            return
        modal = _rendered(node) and _modal(node)
        if modal and key == 0 and out is listed and (on_screen is None or node["backendDOMNodeId"] in on_screen):
            out, depth = moved, 0
        grid = rows.get(node.get("backendDOMNodeId")) if key == 0 and role in GRIDS else None
        drawn = grid and _drawn(*grid)
        control = role in INTERACTIVE or role == "heading"
        keep = bool(_rendered(node) and role not in NEVER_LISTED and (role in DIALOGS or modal or control or drawn or (
            name and (all_nodes or role == "StaticText") and not (role == "StaticText" and _repeats(name, inside)))))
        if keep:
            link = _url(node) if role == "link" else None
            ref = f'{f"f{key}" if key else ""}e{node["backendDOMNodeId"]}'
            line = (f'{"  " * depth}- {role} "{name}"{_extra(node, drawn)} [{ref}]'
                    + (f" -> {link}" if link else ""))
            out.append((depth, role, f"{name}\n{_name(node, 'value')}", line))
        for c in node.get("childIds", []):
            walk(key, by_id, c, depth + int(keep), node if keep and control else inside, out)

    if nodes:
        walk(0, {n["nodeId"]: n for n in nodes}, nodes[0]["nodeId"], 0, None, listed)
    listed, k = moved + listed, len(moved)  # the first k rows are the moved ones
    if find is not None:
        needle, path, hits = find.casefold(), [], set()
        for i, (depth, role, words, _) in enumerate(listed):
            path[depth:] = [i]  # this row and its kept ancestors
            if needle in role.casefold() or needle in words.casefold():
                hits.update(path)
        k = sum(i < k for i in hits)
        listed = [r for i, r in enumerate(listed) if i in hits] or [(0, "", "", f'(nothing matches "{find}")')]
    lines = [row[-1] for row in listed]
    out = [f"{url} · {title}"] + lines[:k] + [BEHIND_NOTE] * bool(k) + lines[k:]
    text = "\n".join(out)
    if len(text) <= max_chars:
        return text
    n = sum(1 for size in accumulate(len(line) + 1 for line in out) if size - 1 <= max_chars)
    return "\n".join(out[:n] + [f"… truncated ({len(out) - n} more lines; use --max)"])


def pick_option(options, text):
    """Index of the option labelled `text` in `options` ([label, unavailable] pairs): exact, else ignoring case;
    whitespace runs count as one space. ValueError (listing the options) when there is none or it is unavailable."""
    norm = lambda s: " ".join(s.split())
    labels = [norm(label) for label, _ in options]
    want = norm(text)
    i = labels.index(want) if want in labels else next(
        (i for i, label in enumerate(labels) if label.lower() == want.lower()), None)
    if i is None:
        raise ValueError(f"no option {want!r} (options: {', '.join(labels)})")
    if options[i][1]:
        raise ValueError(f"option {want!r} is disabled or hidden")
    return i


def type_ahead_target(options, before, keys):
    """The option type-ahead must have selected when typing `keys` moved the selection away from `before`, or None
    when it could be more than one. It selects an option whose label starts with what was typed, or with one key of it
    (a lone or repeated key), so its label starts with one of `keys`."""
    starts = {k.lower() for k in keys}
    hits = [n for n, (label, _) in enumerate(options) if n != before and label.strip()[:1].lower() in starts]
    return hits[0] if len(hits) == 1 else None


def detect_challenge(title, frames):
    if BLOCK_TITLES.fullmatch(title or ""):
        return f"block page ({title})"
    for f in frames:
        m = VENDORS.search(f.get("src") or "")
        if m and f.get("width", 0) >= 30 and f.get("height", 0) >= 30:
            return f"captcha ({m.group(0)})"
    return None


class NotClickable(Exception):
    pass


class TabClosed(Exception):
    """The page's tab is gone (its page or the user closed it): nothing sent to it will be answered again (#146). Not a
    CDPError, so no retry-on-navigation or stale-ref handler takes it for a page that is only loading or changing."""


class Loading(TimeoutError):
    """A call on the page's session that Chrome left unanswered while the page still draws: once a navigation has
    started, Chrome holds the page's calls until the new page commits, so a slow site looks like a hung page (#235)."""


class Crashed(TimeoutError):
    """A call left unanswered because the tab's renderer is gone ("Aw, Snap!", #289)."""


def _value(r):
    """A Runtime.evaluate/callFunctionOn result's value. A JS exception raises CDPError (fail closed: a guard that
    throws must not read as "nothing to object to")."""
    if d := r.get("exceptionDetails"):
        raise CDPError(d.get("exception", {}).get("description") or d.get("text") or "evaluation failed")
    return r["result"].get("value")


class Tab:
    """The agent's page, or (with `parent`) one of its iframes: `target_id` is then the frame id, `owner` the backend
    id of its <iframe> element in `parent`, and `session_id` the frame's own session if it is out of process (`oopif`),
    else its parent's. Input always goes to the page (`top`); Chrome routes it into the frame. `new_doc`: the page has
    not seen the pointer rest at `mouse` (it loaded under it, #183), so a move to that point arrives from nearby.
    `frame_id`: the id Chrome gives this frame. The page's main frame has the target's id until Chrome shows a page it
    prerendered in the tab, whose main frame keeps its own id (#233); `_world` then reads the new one."""

    def __init__(self, cdp, target_id, session_id, mouse=None, *, parent=None, owner=None, oopif=False, key=0):
        self.cdp, self.target_id, self.frame_id, self.sid = cdp, target_id, target_id, session_id
        self.mouse, self.rng, self.new_doc = mouse, random.Random(), False
        self.parent, self.owner, self.oopif, self.key = parent, owner, oopif, key
        self.top = parent.top if parent else self

    async def send(self, method, params=None, **kw):
        """A call on this frame's session. On the page's own session, a "session gone" answer is TabClosed; an
        out-of-process frame's session going away only means that frame went. One left unanswered for its timeout
        raises the reason, judged from one screenshot of the page (1 s; browser-side, unseen by the page): Crashed when
        Chrome refuses it at once, the renderer gone; Loading when Chrome sends one, as it holds the page's calls until a
        pending navigation commits while the page still draws; TimeoutError when it sends none, as a JS dialog or a busy
        script stops the page drawing too. The page's screenshot says nothing about an out-of-process frame's renderer,
        so a call on that frame's own session is never Loading."""
        try:
            return await self.cdp.send(method, params, session_id=self.sid, **kw)
        except CDPError as e:
            if e.code == SESSION_GONE and self.sid == self.top.sid:
                raise TabClosed(str(e)) from e
            raise
        except TimeoutError:
            try:
                await self.cdp.send("Page.captureScreenshot", session_id=self.top.sid, timeout=1)
                why = Loading if self.sid == self.top.sid else TimeoutError
            except CDPError:
                why = Crashed
            except TimeoutError:
                why = TimeoutError
            raise why(f"{method}: no answer") from None

    async def event(self, method, timeout=None):
        return await self.cdp.event(method, session_id=self.sid, timeout=timeout)

    async def ax_tree(self):
        """This frame's AX nodes: an in-process iframe shares its parent's session, so it is named by frame id."""
        params = {"frameId": self.frame_id} if self.parent and not self.oopif else {}
        return (await self.send("Accessibility.getFullAXTree", params))["nodes"]

    # ---- isolated world ---------------------------------------------------------------------------------------
    async def _world(self, method, params, ctx_key):
        """Send a call that runs in the abx isolated world. Its id is asked for before every call (Chrome answers with
        the world it already made for the document): ids are numbered per renderer process, so one kept across a
        navigation to another site can name a page's own context there (#187). When Chrome knows no frame by the
        page's `frame_id`, the main frame changed id (Chrome showed a page it prerendered, or went back from one, #233):
        its id is read and the world asked again."""
        try:
            r = await self.send("Page.createIsolatedWorld", {"frameId": self.frame_id, "worldName": "abx"})
        except CDPError as e:
            if self.parent or "No frame for given id" not in str(e):
                raise
            self.frame_id = (await self.send("Page.getFrameTree"))["frameTree"]["frame"]["id"]
            r = await self.send("Page.createIsolatedWorld", {"frameId": self.frame_id, "worldName": "abx"})
        return await self.send(method, {**params, ctx_key: r["executionContextId"]})

    async def eval(self, expr):
        return _value(await self._world("Runtime.evaluate", {"expression": expr, "returnByValue": True}, "contextId"))

    async def _object(self, backend_id):
        obj = (await self._world("DOM.resolveNode", {"backendNodeId": backend_id}, "executionContextId"))["object"]
        if "objectId" not in obj:
            raise CDPError("DOM.resolveNode: node is detached")
        return obj["objectId"]

    async def call(self, backend_id, fn, *args):
        """Run `fn` with `this` = the node, in the abx world; args are CDP CallArguments."""
        return _value(await self.send("Runtime.callFunctionOn", {"objectId": await self._object(backend_id),
                                                                 "functionDeclaration": fn, "arguments": list(args),
                                                                 "returnByValue": True}))

    async def node(self, backend_id, fn):
        """Run `fn` like `call`, for the node it returns: DOM.describeNode's node (backendNodeId, localName...), or
        None when it returns null."""
        r = await self.send("Runtime.callFunctionOn", {"objectId": await self._object(backend_id),
                                                       "functionDeclaration": fn, "returnByValue": False})
        _value(r)
        oid = r["result"].get("objectId")
        return oid and (await self.send("DOM.describeNode", {"objectId": oid}))["node"]

    async def frame_owners(self):
        """{backend id: frame id} of each OWNERS_JS element in this document that holds a frame, read one at a time in
        the abx world until an index past the last. A document that stops answering (it navigated, or its frame went)
        leaves out the rest."""
        owners = {}
        with suppress(CDPError):
            for i in count():
                el = (await self._world("Runtime.evaluate", {"expression": f"{OWNERS_JS}[{i}]"}, "contextId"))["result"]
                if "objectId" not in el:
                    break
                node = (await self.send("DOM.describeNode", {"objectId": el["objectId"]}))["node"]
                if "frameId" in node:
                    owners[node["backendNodeId"]] = node["frameId"]
        return owners

    async def _holder(self, attr):
        """The DOM.describeNode tree, whole and through shadow roots, of the node in this document that holds every
        element with attribute `attr`, open shadow roots included, found by one isolated-world call (HOLDER_JS); None
        when no element has it."""
        top = (await self._world("Runtime.evaluate", {"expression": f"{HOLDER_JS}('{attr}')"}, "contextId"))["result"]
        if "objectId" not in top:
            return None
        return (await self.send("DOM.describeNode", {"objectId": top["objectId"], "depth": -1, "pierce": True}))["node"]

    async def rows(self):
        """{backend id: (aria-rowcount, [aria-rowindex of each element in it, in order])} of the elements in this
        document that set aria-rowcount, for `format_snapshot` (#354). Rows inside a grid in it that sets its own
        aria-rowcount are that grid's, not its. Chrome's AX tree has neither attribute."""
        top = await self._holder("aria-rowcount")
        return {n["backendNodeId"]: (rowcount, [i for _, i in _attrs(n, "aria-rowindex", "aria-rowcount")])
                for n, rowcount in _attrs(top, "aria-rowcount")} if top else {}

    async def read(self, expr, default, wait=5.0):
        """eval that rides out navigations (context destroyed / no frame, or held until the new page commits: Loading):
        retries, then returns `default`. A page that does not answer (a JS dialog is open, it hangs or crashed) raises
        TimeoutError."""
        end = time.monotonic() + wait
        while True:
            try:
                return await self.eval(expr)
            except (CDPError, Loading):
                if time.monotonic() > end:
                    return default
                await asyncio.sleep(0.2)

    async def location(self):
        """[url, title]; ["", ""] if the page stays unreadable (mid-navigation) for 5 s. On Chrome's own error page
        (chrome-error://) the url is the one it failed to load, so pacing and backoff go to the right domain. A tab
        whose first page has not arrived reads as about:blank (Chrome answers there instead of holding the read) and
        its history entry has no URL yet, so its url is "", as on a page still loading (#336)."""
        url, title = await self.read("[location.href, document.title]", ["", ""])
        if url.startswith("chrome-error:") or url == "about:blank":
            h = await self.send("Page.getNavigationHistory")
            url = h["entries"][h["currentIndex"]]["url"]
        return [url, title]

    async def challenge(self):
        title, frames = await self.read(f"[document.title, {FRAMES_JS}]", ["", []])
        return detect_challenge(title, frames)

    async def viewport(self):
        """(width, height, scroll x, scroll y) of the visible page, CSS px."""
        v = (await self.send("Page.getLayoutMetrics"))["cssVisualViewport"]
        return v["clientWidth"], v["clientHeight"], v["pageX"], v["pageY"]

    async def on_screen(self, modals, seen=False):
        """The modal ids (a list, or `modal_ids`' {id: descendant ids}) not provably off screen. A closed drawer can
        keep aria-modal=true while its box sits wholly outside the viewport. A zero-area box (Headless UI: a wrapper
        whose children are position:fixed) is judged by its first descendant box with area; with none, it is shown.
        With `seen`, the element it was judged by must also be visible to a person (SEEN_JS: not visibility:hidden,
        not nearly transparent)."""
        vw, vh = (await self.viewport())[:2]
        inside = modals if isinstance(modals, dict) else {}
        shown = set()
        for b in modals:
            for m in [b, *inside.get(b, ())]:
                try:
                    x, y, w, h = await self.box(m)
                except NotClickable:  # no box: the modal is not rendered; a descendant is skipped
                    if m == b:
                        break
                    continue
                if w and h:
                    if x < vw and y < vh and x + w > 0 and y + h > 0 and not (seen and await self.call(m, SEEN_JS)):
                        shown.add(b)
                    break
            else:
                if not (seen and await self.call(b, SEEN_JS)):
                    shown.add(b)
        return shown

    async def settle(self, max_s=10.0, nav_s=0.0):
        """Wait until the page stops changing; with nav_s, not before nav_s seconds unless the URL has changed
        (catches JS-delayed navigations). A poll is calm when either rule holds; done after 2 calm polls in a row on a
        complete document:
        1. [href, text length, readyState] equals the previous poll (the original rule, kept so no page settles later
           than before: tickers, clocks, hidden nodes, streams);
        2. the whole poll, text hash included, was already seen in this settle: a carousel only cycles through text it
           has shown, so rule 1 alone waited out the timeout on it (#1).
        Returns True when rule 1 alone would have stopped here, "cycling" when only rule 2 let it stop (a carousel, a
        loading animation, or a pause in loading on such a page: content may still be missing), False on timeout."""
        prev, same, calm, seen, first, start = None, 0, 0, set(), None, time.monotonic()
        while time.monotonic() < start + max_s:
            await asyncio.sleep(0.3)
            cur = await self.read(SETTLE_JS, None, 0)
            if cur is None:  # mid-navigation
                prev, same, calm, seen = None, 0, 0, set()
                continue
            same = same + 1 if cur[:3] == prev else 0
            calm = calm + 1 if same or tuple(cur) in seen else 0
            prev, first = cur[:3], first or cur[0]
            seen.add(tuple(cur))
            if calm >= 2 and cur[2] == "complete" and (cur[0] != first or time.monotonic() - start >= nav_s):
                return True if same >= 2 else "cycling"
        return False

    async def screenshot(self, path):
        """Viewport PNG in CSS pixels, so a point in the image is a point for `click x,y`."""
        w, h, x, y = await self.viewport()
        clip = {"x": x, "y": y, "width": w, "height": h, "scale": 1 / await self.eval("devicePixelRatio")}
        data = (await self.send("Page.captureScreenshot", {"format": "png", "clip": clip}))["data"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(data))
        return path

    # ---- pointer ------------------------------------------------------------------------------------------------
    async def mouse_event(self, **p):
        await self.send("Input.dispatchMouseEvent", p)

    async def move_to(self, x, y, target_width=40, buttons=0):
        """`buttons` 1: with the left button held (`drag`)."""
        size = (await self.viewport())[:2]
        if self.mouse is None:
            self.mouse = human.initial_pointer(*size, self.rng)
        start = self.mouse
        if self.new_doc and start == (x, y):
            start = human.approach_start(start, size, self.rng)
        t0 = time.monotonic()
        for px, py, t in human.mouse_path(start, (x, y), target_width, self.rng, size)[1:]:
            await asyncio.sleep(max(0.0, t0 + t / 1000 - time.monotonic()))
            await self.mouse_event(type="mouseMoved", x=px, y=py, button="left" if buttons else "none",
                                   buttons=buttons)
        self.mouse, self.new_doc = (x, y), False

    async def wheel(self, total_px, sideways=False, moved=None):
        """`moved` (async, no args): asked after each step; when false, the rest is not sent (#287). Each step waits its
        gap before it goes out, so it never follows at once a read or ack the page held until its long task ended."""
        for d, ms in human.scroll_steps(total_px, self.rng):
            await asyncio.sleep(ms / 1000)
            await self.mouse_event(type="mouseWheel", x=self.mouse[0], y=self.mouse[1], deltaX=d if sideways else 0,
                                   deltaY=0 if sideways else d)
            if moved and not await moved():
                return

    async def click_at(self, x, y, target_width=40):
        await self.move_to(x, y, target_width)
        await self.press(x, y)

    async def press(self, x, y):
        await self.mouse_event(type="mousePressed", x=x, y=y, button="left", buttons=1, clickCount=1)
        await asyncio.sleep(human.hold_ms(self.rng) / 1000)
        await self.mouse_event(type="mouseReleased", x=x, y=y, button="left", buttons=0, clickCount=1)

    async def drag(self, x, y, drop):
        """Press at (x, y), wait as a press does, move with the left button held along a `mouse_path` to the point the
        async `drop(x, y)` gives, wait again, release there (#347). `drop` runs before the press, so it may refuse."""
        ex, ey = await drop(x, y)
        await self.mouse_event(type="mousePressed", x=x, y=y, button="left", buttons=1, clickCount=1)
        await asyncio.sleep(human.hold_ms(self.rng) / 1000)
        await self.move_to(ex, ey, buttons=1)
        await asyncio.sleep(human.hold_ms(self.rng) / 1000)
        await self.mouse_event(type="mouseReleased", x=ex, y=ey, button="left", buttons=0, clickCount=1)

    async def box(self, backend_id):
        try:
            q = (await self.send("DOM.getContentQuads", {"backendNodeId": backend_id}))["quads"]
        except CDPError:
            q = []
        if not q:
            raise NotClickable("hidden")
        # An inline element's quads are its pieces in order, an out-of-flow child's too (#180: a label's 1x1 visually
        # hidden input comes first): the first one at least 4x4 is where a person would press.
        sides = [(c[0::2], c[1::2]) for c in q]
        xs, ys = next((s for s in sides if max(s[0]) - min(s[0]) >= 4 and max(s[1]) - min(s[1]) >= 4), sides[0])
        ox, oy = await self.root().origin()  # quads are in the local root's viewport
        return min(xs) + ox, min(ys) + oy, max(xs) - min(xs), max(ys) - min(ys)

    # ---- frames: below, points are in the page's (top-level) viewport -------------------------------------------
    def root(self):
        """The frame whose session this one shares (its local root): the page, or the out-of-process frame."""
        return self if self.parent is None or self.oopif else self.parent.root()

    async def frame_box(self):
        """[x, y, w, h] of this frame's viewport (its <iframe>'s content box)."""
        if (box := await self.parent.call(self.owner, FRAME_BOX_JS)) is None:
            raise NotClickable("transformed iframe")
        x, y, w, h = box
        ox, oy = await self.parent.origin()
        return [x + ox, y + oy, w, h]

    async def origin(self):
        return (await self.frame_box())[:2] if self.parent else [0, 0]

    async def scroll(self):
        return (await self.viewport())[2:] if self.parent is None else await self.eval("[scrollX, scrollY]")

    async def hidden(self, backend_id, text=True, file_ok=False):
        """'' if neither the element nor any <iframe> around it is hidden, else why not (STYLE_JS)."""
        file_arg = [{"value": True}] if file_ok else []  # only `upload` passes it
        return (await self.call(backend_id, STYLE_JS, {"value": text}, *file_arg)
                or (self.parent and await self.parent.hidden(self.owner, False)) or "")

    async def blocked(self, backend_id):
        """'' unless the element, or an <iframe> around it, is inert or outside an open modal (BLOCKED_JS)."""
        return (await self.call(backend_id, BLOCKED_JS)
                or (self.parent and await self.parent.blocked(self.owner)) or "")

    async def clips(self, backend_id):
        """Rects the element's click point must be inside: its scroll container, then each frame and the scroll
        container around that frame, innermost first."""
        out = []
        if sc := await self.call(backend_id, SCROLLER_JS):
            ox, oy = await self.origin()
            out.append([sc[0] + ox, sc[1] + oy, sc[2], sc[3]])
        return out + await self.frame_clips()

    async def frame_clips(self):
        """`clips` around this frame's viewport: its <iframe>'s content box, then what clips that <iframe>."""
        return [await self.frame_box(), *await self.parent.clips(self.owner)] if self.parent else []

    async def cuts(self, backend_id):
        """[x, y, w, h, wheel] of each box that clips the element, innermost first: the ancestors CLIPS_JS lists, then
        each frame's viewport (which a wheel scrolls) and the ancestors that clip that frame's <iframe>."""
        out = []
        if rows := await self.call(backend_id, CLIPS_JS):
            ox, oy = await self.origin()
            out = [[x + ox, y + oy, w, h, wheel] for x, y, w, h, wheel in rows]
        if self.parent:
            out += [[*await self.frame_box(), True], *await self.parent.cuts(self.owner)]
        return out

    async def strip(self, backend_id, vw, vh):
        """[left, top, right, bottom] of the on-screen part of the strip around the element (STRIP_JS): inside the
        viewport and every frame around the element's, and what clips those frames. None: no strip. The element's own
        scroll container does not bound it: that may sit inside the strip and scroll with it (a board's lists)."""
        if not (sc := await self.call(backend_id, STRIP_JS)):
            return None
        ox, oy = await self.origin()
        rects = [[sc[0] + ox, sc[1] + oy, sc[2], sc[3]], [0, 0, vw, vh], *await self.frame_clips()]
        return [max(r[0] for r in rects), max(r[1] for r in rects),
                min(r[0] + r[2] for r in rects), min(r[1] + r[3] for r in rects)]

    async def first_part(self, backend_id):
        """The node `type` clicks: a date or time <input>'s first shown part (Month, Hours; Day when the page hides
        Month), the first spinbutton in its user-agent shadow tree that is not hidden, else the node. Keys go to the
        part a click lands on, and a click elsewhere in the box lands on a later part or the picker (#283). None when
        the page shows the field and hides every part: a click on the box focuses none, and the keys change nothing
        (#312)."""
        if not await self.call(backend_id, DATE_FIELD_JS):
            return backend_id
        node = (await self.send("DOM.describeNode", {"backendNodeId": backend_id, "depth": -1, "pierce": True}))["node"]
        parts = list(_parts(node, "role", "spinbutton"))
        for part in parts:
            if not await self.hidden(part):
                return part
        return None if parts and not await self.hidden(backend_id) else backend_id

    async def thumb(self, backend_id):
        """The node whose box the pointer goes to on `backend_id`: a range <input>'s thumb, a DIV with id "thumb" in its
        user-agent shadow tree, else the node. A press elsewhere on a range moves the thumb there and sets a new value;
        a press on the thumb only focuses the range (#346)."""
        if not await self.call(backend_id, RANGE_JS):
            return backend_id
        node = (await self.send("DOM.describeNode", {"backendNodeId": backend_id, "depth": -1, "pierce": True}))["node"]
        return next(_parts(node, "id", "thumb"), backend_id)

    async def hover_node(self, backend_id):
        """click_node's guarded path to the element, then leave the pointer there (no press)."""
        await self.click_node(backend_id, press=False)

    async def drop_point(self, backend_id):
        """Where `drag --to` releases over the element (#347): a `click_point` of the part of its box that the viewport
        and every box clipping it show, on both axes (no wheel brings more of it into view: the source is pressed where
        it is), where the browser hit-tests the element. Where it hits something else, the next point comes from the
        largest part outside that node's box, 4 points at most: a banner over half the element leaves the other half
        (R347-1). Else NotClickable, before the press, also at once for a cover `hit_cover` gives no node for (one that
        spans the viewport)."""
        vw, vh = (await self.top.viewport())[:2]
        x0, y0, w, h = await self.box(backend_id)
        x1, y1 = x0 + w, y0 + h
        for cx, cy, cw, ch, *_ in [*await self.cuts(backend_id), (0, 0, vw, vh)]:
            x0, y0, x1, y1 = max(x0, cx), max(y0, cy), min(x1, cx + cw), min(y1, cy + ch)
        if x1 <= x0 or y1 <= y0:
            raise NotClickable("off-screen")
        part = (x0, y0, x1 - x0, y1 - y0)
        for _ in range(4):
            x, y = human.click_point(part, self.rng)
            reason, cover = await self.hit_cover(backend_id, x, y)
            if not reason:
                return x, y
            if not cover:
                break
            frame, (node, _), _ = cover
            if not (part := _outside(part, await frame.box(node))):
                break
        raise NotClickable(reason)

    async def click_node(self, backend_id, text=True, press=True, file_ok=False, then=None, room=None):
        """Guarded click: refuse hidden/covered elements, and text nodes unless `text`; wheel (never script-scroll)
        until the point is hittable. A point covered in the viewport (a fixed or sticky header or footer) is wheeled
        toward the middle of its scroller, unless the cover is a backdrop, is also where the wheel would bring the
        point, or the last wheel left the point under the same cover: the box stopped, or the cover moved with it
        (#174). A point outside a strip that scrolls sideways is wheeled across it once nothing cuts it off
        vertically (#182). A wheel step that leaves the box where it was ends the burst, and the node under the pointer
        is not wheeled from again in this act; after that, the pointer wheels only from a point `_wheel_toward`
        approves, else `off-screen` (#287). `file_ok`
        (upload): see-through file inputs, see STYLE_JS and COVER_JS. A press on a natively disabled control
        (`:disabled`: no mousedown or click reaches the page) is refused before any input; a hover is not (#277). The
        point comes from the part of `thumb`'s box inside the element's: a custom thumb can overflow its range, and a
        box around the range can crop that part. Every check still judges the element (#346). The element's box is
        first cut to what its clipping ancestors show (`_shown`, #181), and the point comes from that part; with
        nothing left, `scrolled out of its container`, before any input. `then` (`drag`, #347): called with the point
        in place of the press, after the same checks. `room` (dx, dy): the point comes from the part where a point dx,
        dy px further is in the viewport too, when there is one. When the page names another node a person presses for
        this one (TARGET_JS: a checkbox's label, an empty-box link's content), that node is clicked, guards and all;
        returns True when it was a <label>."""
        if target := await self.node(backend_id, TARGET_JS):
            return (await self.click_node(target["backendNodeId"], text, press, file_ok, then, room)
                    or target["localName"] == "label")
        if reason := (await self.hidden(backend_id, text, file_ok) or await self.blocked(backend_id)
                      or press and await self.call(backend_id, DISABLED_JS)):
            raise NotClickable(reason)
        part = await self.thumb(backend_id)
        fx, fy = human.click_point((0, 0, 1, 1), self.rng)  # same relative point on every re-measure
        top, last, seen, held, stuck, ate = self.top, None, None, None, False, set()
        anchor, f = backend_id, self
        while f.parent:
            anchor, f = f.owner, f.parent

        async def moved():
            """Whether the box left `seen` (re-read every 16 ms, a frame, for a burst's 0.3 s settle); if not, the node
            under the pointer took the step and goes in `ate`."""
            nonlocal seen
            for _ in range(20):
                if (now := (await self.box(backend_id))[:2]) != seen:
                    seen = now
                    return True
                await asyncio.sleep(0.016)
            ate.add((await top.hit_at(*top.mouse))[0])
            return False

        for _ in range(30):
            vw, vh = (await top.viewport())[:2]
            x, y, w, h = await self.box(backend_id)
            clips, strip = await self.clips(backend_id), await self.strip(backend_id, vw, vh)
            if not (shown := _shown((x, y, w, h), await self.cuts(backend_id), strip)):
                raise NotClickable("scrolled out of its container")
            ax, ay, aw, ah = shown if part == backend_id else _overlap(await self.box(part), shown)
            if room:
                ax, ay, aw, ah = _overlap((ax, ay, aw, ah), (max(0, -room[0]), max(0, -room[1]),
                                                             vw - abs(room[0]), vh - abs(room[1])))
            px, py = ax + fx * aw, ay + fy * ah
            out = next((r for r in clips if not (r[0] <= px < r[0] + r[2] and r[1] <= py < r[1] + r[3])), None)
            cut = strip and not strip[0] <= px < strip[2]
            if 0 <= px < vw and 0 <= py < vh and not out and not cut:
                reason, cover = await self.hit_cover(backend_id, px, py, file_ok)
                if reason:
                    if not cover or cover == held or not await top._wheel_toward(
                            py, clips[0] if clips else None, vw, vh, px, anchor, cover):
                        raise NotClickable(reason)
                    held = cover
                    continue
                await top.move_to(px, py, aw)
                # Again after the move: the path can leave a hover menu, which then closes; never press what replaced it.
                # A hover presses nothing and what it reveals may cover the element, so it only checks it is still shown.
                if reason := (await self.cover(backend_id, px, py, file_ok) if press
                              else await self.hidden(backend_id, text)):
                    raise NotClickable(reason)
                return await (then or top.press)(px, py) if press else None
            across = cut and 0 <= py < vh and all(r[1] <= py < r[1] + r[3] for r in clips)
            if (x, y) == last and (across or stuck):
                raise NotClickable("off-screen")
            stuck, last = (x, y) == last, (x, y)
            seen = last
            if not await (top._wheel_across(px, py, strip) if across
                          else top._wheel_toward(py, out, vw, vh, px, anchor, avoid=ate, moved=moved)):
                raise NotClickable("off-screen")
        raise NotClickable("off-screen")

    async def cover(self, backend_id, x, y, file_ok=False):
        """'' if the node the browser hit-tests at page viewport point (x, y) is the element or inside it, and (in a
        frame) each <iframe> around it is what its parent hit-tests there; else why not."""
        return (await self.hit_cover(backend_id, x, y, file_ok))[0]

    async def hit_at(self, x, y):
        """(backend id, frame id) of the node the browser hit-tests at page viewport point (x, y) in this frame's
        local root, in-process frames inside it included."""
        root = self.root()
        (ox, oy), (sx, sy) = await root.origin(), await root.scroll()
        r = await self.send("DOM.getNodeForLocation", {"x": int(x - ox + sx), "y": int(y - oy + sy),
                                                       "includeUserAgentShadowDOM": True,
                                                       "ignorePointerEventsNone": False})
        return r["backendNodeId"], r.get("frameId", self.frame_id)

    async def off_pane(self, x, y):
        """'' when a wheel at page viewport point (x, y) scrolls a pane of this frame's that holds no focused number
        field, else why not (OFF_PANE_JS); 'frame' for a point in another frame, which is not judged (#288)."""
        node, frame = await self.hit_at(x, y)
        return "frame" if frame != self.frame_id else await self.call(node, OFF_PANE_JS)

    async def hit_cover(self, backend_id, x, y, file_ok=False, around=False):
        """(`cover`'s answer, a hit in a frame around this one judged there as a cover of the <iframe> this frame sits
        in; for a cover a wheel might move the element out from under, (the frame that hit-tested it, its `hit_at`
        there, whether that frame is around the element's: `around`), else None: the cover spans its frame's viewport,
        is in a frame neither this one nor around it, or could not be read)."""
        node, frame = hit = await self.hit_at(x, y)
        if frame != self.frame_id:
            f = self
            while f.parent and f.parent.frame_id != frame:
                f = f.parent
            reason, cover = await f.parent.hit_cover(f.owner, x, y, around=True) if f.parent else ("", None)
            return reason or ("covered by iframe" if self.parent is None
                              else "covered (by something outside its frame)"), cover
        if node != backend_id and (
                reason := await self.call(backend_id, COVER_JS, {"objectId": await self._object(node)},
                                          {"value": file_ok})):
            label, spans = await self.name_cover(node, backend_id)
            return label or reason, None if spans else (self, hit, around)
        root = self.root()
        return await root.parent.hit_cover(root.owner, x, y, around=True) if root.parent else ("", None)

    async def name_cover(self, hit, target):
        """(`covered by <role> "<name>" (close: <ref>)` for what `describe_cover` names over `target` at hit node `hit`,
        with the ref `snapshot` printed, '' when unsure; whether `hit` spans the viewport, true when unreadable).
        Only on the error path: one AX read, and when the hit node spans the viewport, the named dialogs' boxes."""
        try:
            nodes = await self.ax_tree()
            spans = bool(await self.call(hit, SPANS_JS))
            shown = await self.on_screen(modal_ids(nodes, _named_dialog), seen=True) if spans else set()
        except CDPError:  # a node gone meanwhile: keep main's message
            return "", True
        if (found := describe_cover(nodes, hit, target, spans=spans, shown=shown)) is None:
            return "", spans
        label, close = found
        ref = f' (close: {"f%d" % self.key if self.key else ""}e{close})' if close else ""
        return f"covered by {label}{ref}", spans

    async def _wheel_toward(self, py, sc, vw, vh, px, target, cover=None, avoid=(), moved=None):
        """Wheel over the scroll container `sc` (if on screen) or the page, bringing `py` to its middle, the pointer at
        a point where the wheel moves that container (`_wheel_point`, #287; `target`: the act's target or the <iframe>
        here that holds it): where it rests, else in the target's column `px` (a few px off it, so the wheel's x is
        never the click's) on the middle row, then on rows further out, then just inside the container's top and
        bottom edges in that column and its left and right edges on the middle row. Each is tried first with the
        points whose content the wheel will carry under it, then alone. With no such point (one in a frame is not
        judged), where it rests if inside the container's on-screen part, else a random point of it; but once a step
        has moved nothing in this act (`avoid`: what took it, never wheeled from again), False and no input.
        `moved`: `wheel`'s, so what takes the wheel unseen (a map that zooms) gets one step, not a burst.
        For a point (`px`, `py`) covered in place, `cover` is `hit_cover`'s: False, and no input, when its frame hits
        the same node at (`px`, middle), where the wheel would bring the point. Else the pointer first goes where the
        frame that scrolls gets the wheel itself: over the cover when that is in a frame around the element's (over the
        element's frame the wheel would chain to it unseen), else to a point on the middle row, off the strip under a
        bar."""
        at, area, moves = (px, py), (0, 0, vw, vh), None
        if sc:
            top, bottom = max(sc[1], 0), min(sc[1] + sc[3], vh)
            if bottom - top > 10:
                area, moves = (max(sc[0], 0), top, min(sc[0] + sc[2], vw) - max(sc[0], 0), bottom - top), sc
            else:
                py = sc[1] + sc[3] / 2  # container itself is off-screen: scroll the page to it first
        (left, top, w, h), rest = area, self.mouse or (-1, -1)
        mid, inset, limit = top + h / 2, lambda: self.rng.uniform(2, 10), 0.7 * vh
        delta = max(-limit, min(limit, py - mid))

        def column():
            return min(max(px + self.rng.uniform(-12, 12), left), left + w - 1)

        def path(x, y):
            return [(x, y)] + [(x, y + delta * f) for f in (0.5, 1) if top <= y + delta * f < top + h]

        if cover:
            frame, hit, around = cover
            if await frame.hit_at(px, mid) == hit:
                return False
            to = at if around else (await self._wheel_point(moves, [path(column(), mid)], target)
                                    or human.click_point((left, mid, w, 0), self.rng))
        else:
            keep = left <= rest[0] < left + w and top <= rest[1] < top + h
            rows = [top + h * (f + self.rng.uniform(-0.05, 0.05)) for f in (0.5, 0.7, 0.3, 0.9, 0.1)]
            points = ([rest] if keep else []) + [(column(), y) for y in rows] + [
                (column(), top + inset()), (column(), top + h - inset()), (left + inset(), rows[0]),
                (left + w - inset(), rows[0])]
            to = await self._wheel_point(moves, [path(*p) for p in points] + [[p] for p in points], target, avoid)
            if not to and avoid:
                return False
            to = to or (rest if keep else human.click_point(area, self.rng))
        if to != self.mouse:
            await self.move_to(*to, area[2])
        await self.wheel(delta, moved=moved)
        await asyncio.sleep(0.3)
        return True

    async def _wheel_point(self, sc, paths, target, avoid=()):
        """The first point of the first of `paths` at every point of which a wheel moves the scroll container `sc`
        (None: the page), else None: the node the browser hits there is in this frame, not in `avoid`, and WHEEL_JS
        finds it outside a focused element that does not hold `target`, with `sc` as its scroll container (#287)."""
        t = {"objectId": await self._object(target)}
        for path in paths:
            for x, y in path:
                node, frame = await self.hit_at(x, y)
                if frame != self.frame_id or node in avoid or await self.call(node, WHEEL_JS, t) != sc:
                    break
            else:
                return path[0]
        return None

    async def _wheel_across(self, px, py, strip):
        """Wheel the strip whose on-screen part is `strip` ([left, top, right, bottom], `Tab.strip`) sideways (deltaX
        steps, as a trackpad swipe), bringing `px` to the middle of that part, the pointer first going to a random point
        of it on row `py` unless already over it. False, and no input, when no part of it is on screen on that row."""
        left, top, right, bottom = strip
        if right - left <= 10 or not top <= py < bottom:
            return False
        mx, my = self.mouse or (-1, -1)
        if not (left <= mx < right and top <= my < bottom):
            await self.move_to(*human.click_point((left, py, right - left, 0), self.rng), right - left)
        limit = 0.7 * (right - left)
        await self.wheel(max(-limit, min(limit, px - (left + right) / 2)), sideways=True)
        await asyncio.sleep(0.3)
        return True

    # ---- keyboard -----------------------------------------------------------------------------------------------
    async def keys(self, events, gap_ms=(50, 120)):
        for e in events:
            await self.send("Input.dispatchKeyEvent", e)
            await asyncio.sleep(self.rng.uniform(*gap_ms) / 1000)

    async def type_text(self, text, until=None):
        """Type `text` key by key. With `until` (async, no args): stop as soon as it returns true after a key, and keep
        each pause short enough for a <select>'s type-ahead, which forgets the typed prefix after 1 s.
        Returns whether `until` became true (False without one)."""
        for ch, (dwell, flight) in zip(text, human.key_timings(len(text), self.rng)):
            ev = human.char_key_events(ch)
            down = next(i for i, e in enumerate(ev) if e.get("text"))
            await self.keys(ev[:down], gap_ms=(15, 45))
            await self.send("Input.dispatchKeyEvent", ev[down])
            await asyncio.sleep(dwell / 1000)
            await self.keys(ev[down + 1:], gap_ms=(15, 45))
            if until:
                if await until():
                    return True
                flight = min(flight, 600)
            await asyncio.sleep(flight / 1000)
        return False

    async def ax_node(self, backend_id):
        """The node's AX node as `snapshot` lists it; None while the page hides it (no AX node, or an ignored one:
        display:none, aria-hidden). NotClickable("detached") once the node has left its document (#349)."""
        node = next((n for n in await self.ax_tree() if n.get("backendDOMNodeId") == backend_id), None)
        if node and _rendered(node):
            return node
        if not await self.call(backend_id, "function () { return this.isConnected; }"):
            raise NotClickable("detached")
        return None

    async def expanded(self, backend_id):
        """Whether the node's popup (a <select>'s menu) is open, per the accessibility tree."""
        nodes = await self.ax_tree()
        node = next((n for n in nodes if n.get("backendDOMNodeId") == backend_id), {})
        return any(p["name"] == "expanded" and p["value"].get("value") for p in node.get("properties", []))

