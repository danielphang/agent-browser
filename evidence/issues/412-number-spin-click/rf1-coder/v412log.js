(function () {
  var log = [];
  function put(s) { log.push(s); var p = document.getElementById('log'); if (p) p.textContent = 'LOG ' + log.join(' | '); }
  function id(t) { return (t && t.id) || (t && t.localName) || '?'; }
  document.addEventListener('mousedown', function (e) {
    var t = e.target, r = t.getBoundingClientRect();
    put('down ' + id(t) + ' fx=' + ((e.clientX - r.left) / r.width).toFixed(3) + ' fy=' + ((e.clientY - r.top) / r.height).toFixed(3) + ' val=' + JSON.stringify(t.value) + ' trusted=' + e.isTrusted);
  }, true);
  document.addEventListener('input', function (e) { put('input ' + id(e.target) + ' type=' + (e.inputType || 'none') + ' val=' + JSON.stringify(e.target.value)); }, true);
  document.addEventListener('keydown', function (e) { put('key ' + e.key); }, true);
  document.addEventListener('focusin', function (e) { put('focus ' + id(e.target)); }, true);
})();
