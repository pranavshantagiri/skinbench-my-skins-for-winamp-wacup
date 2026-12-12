/* Sprite inspector: shows a skin bitmap zoomed with every sprite rect from
   sprites.js outlined. Hovering a rect highlights where it lands in the preview. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var $ = function (id) { return document.getElementById(id); };
  var cur = 'main', scale = 2, hover = null;

  function winOf(el) {
    var g = el.split('.')[0];
    return { main: 'main', mainShade: 'main', eq: 'eq', eqShade: 'eq', pl: 'pl', plShade: 'pl' }[g] || null;
  }

  function fillSelect() {
    var sel = $('insp-bmp'), m = SB.app.model, B = SB.sprites.bitmaps;
    sel.innerHTML = Object.keys(B).map(function (k) {
      var e = m && m.bmp[k], tag = '';
      if (e) tag = e.placeholder ? ' (missing)' : e.fallbackFrom ? ' (= ' + B[e.fallbackFrom].file + ')' : e.error ? ' (error)' : '';
      return '<option value="' + k + '">' + B[k].file + tag + '</option>';
    }).join('');
    sel.value = cur;
  }

  function draw() {
    var m = SB.app.model, g = SB.app.gfx;
    var cv = $('insp-canvas'), ctx = cv.getContext('2d');
    if (!m || !g) { cv.width = cv.height = 1; $('insp-info').textContent = ''; return; }
    var e = m.bmp[cur], spec = SB.sprites.bitmaps[cur], src = g.c[cur];
    var W = Math.max(src.width, spec.w), H = Math.max(src.height, spec.h);
    var z = +$('insp-scale').value;
    if (!z) z = Math.max(1, Math.min(6, Math.floor(($('insp-scroll').clientWidth - 4) / W) || 1));
    scale = z;
    cv.width = W * z; cv.height = H * z;
    ctx.imageSmoothingEnabled = false;
    ctx.fillStyle = '#0e0f12'; ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.drawImage(src, 0, 0, src.width * z, src.height * z);
    // expected bounds
    ctx.setLineDash([4, 3]); ctx.strokeStyle = 'rgba(255,255,255,0.45)'; ctx.lineWidth = 1;
    ctx.strokeRect(0.5, 0.5, spec.w * z - 1, spec.h * z - 1);
    ctx.setLineDash([]);
    var labels = $('insp-labels').checked;
    ctx.font = '10px ui-monospace, Consolas, monospace';
    ctx.textBaseline = 'top';
    SB.sprites.forBitmap(cur).forEach(function (d) {
      var out = d.x + d.w > src.width || d.y + d.h > src.height;
      var on = hover && hover.id === d.id;
      ctx.strokeStyle = on ? '#ff40a0' : out ? 'rgba(255,107,107,0.9)' : d.u ? 'rgba(242,184,75,0.9)' : 'rgba(90,169,255,0.85)';
      ctx.lineWidth = on ? 2 : 1;
      if (on) { ctx.fillStyle = 'rgba(255,64,160,0.25)'; ctx.fillRect(d.x * z, d.y * z, d.w * z, d.h * z); }
      ctx.strokeRect(d.x * z + 0.5, d.y * z + 0.5, d.w * z - 1, d.h * z - 1);
      if (labels && d.w * z >= 18 && d.h * z >= 10) {
        var name = d.id.replace(/^[a-z]+\./, '');
        if (d.frame) name = name.replace(/^.*\./, '');
        var tw = ctx.measureText(name).width;
        if (tw + 4 > d.w * z && d.h * z < 22) return;
        ctx.fillStyle = 'rgba(0,0,0,0.65)'; ctx.fillRect(d.x * z + 1, d.y * z + 1, Math.min(tw + 4, d.w * z - 2), 11);
        ctx.fillStyle = '#fff'; ctx.save(); ctx.beginPath(); ctx.rect(d.x * z + 1, d.y * z + 1, d.w * z - 2, d.h * z - 2); ctx.clip();
        ctx.fillText(name, d.x * z + 3, d.y * z + 2); ctx.restore();
      }
    });
    var info = spec.file + ': ';
    if (e.placeholder) info += 'missing, placeholder ' + spec.w + 'x' + spec.h;
    else if (e.fallbackFrom) info += 'missing, using ' + SB.sprites.bitmaps[e.fallbackFrom].file;
    else info += e.info.width + 'x' + e.info.height + ', ' + e.info.bpp + ' bpp, ' + e.info.compressionName + (e.info.topDown ? ', top-down' : '') + ' · ' + e.path;
    info += ' · expected ' + spec.w + 'x' + spec.h + ' (dashed). Blue = sprite, amber = uncertain [U], red = outside bitmap.';
    $('insp-info').textContent = info;
  }

  function highlightFor(d) {
    var S = SB.state, g = SB.app.gfx;
    if (!d) { S.highlight = null; S.changed(); return; }
    var win = d.el ? winOf(d.el) : null;
    var rects = [];
    if (win && g) g.drawn[win].forEach(function (r) { if (r.id === d.id) rects.push([r.x, r.y, r.w, r.h]); });
    if (!rects.length && d.el) {
      var pd = SB.win.pl.dims(S);
      var r = SB.layout.resolve(d.el, pd[0], pd[1]);
      if (r) rects.push(r);
    }
    S.highlight = win && rects.length ? { win: win, rects: rects } : null;
    S.changed();
  }

  function onMove(e) {
    var cv = $('insp-canvas'), r = cv.getBoundingClientRect();
    var x = (e.clientX - r.left) / scale, y = (e.clientY - r.top) / scale;
    var best = null;
    SB.sprites.forBitmap(cur).forEach(function (d) {
      if (x >= d.x && y >= d.y && x < d.x + d.w && y < d.y + d.h && (!best || d.w * d.h < best.w * best.h)) best = d;
    });
    if (best !== hover) {
      hover = best;
      draw();
      highlightFor(best);
    }
    var txt = 'x ' + Math.floor(x) + ', y ' + Math.floor(y);
    if (best) {
      var pd = SB.win.pl.dims(SB.state), dst = best.el && SB.layout.resolve(best.el, pd[0], pd[1]);
      txt = best.id + (best.u ? ' [U]' : '') + '  src ' + [best.x, best.y, best.w, best.h].join(',') + (dst ? '  → ' + best.el + ' @ ' + dst.slice(0, 2).join(',') : '') + '\n' + txt;
    }
    $('insp-hover').textContent = txt;
  }

  function select(k) { cur = k; hover = null; fillSelect(); draw(); }

  function init() {
    $('insp-bmp').addEventListener('change', function () { select(this.value); });
    $('insp-scale').addEventListener('change', draw);
    $('insp-labels').addEventListener('change', draw);
    $('insp-canvas').addEventListener('mousemove', onMove);
    $('insp-canvas').addEventListener('mouseleave', function () { hover = null; draw(); highlightFor(null); $('insp-hover').textContent = ''; });
    SB.bus.on('skin', function () { fillSelect(); draw(); });
    SB.bus.on('tab', function (t) { if (t === 'sprites') draw(); });
    $('insp-hover').style.whiteSpace = 'pre-wrap';
    fillSelect();
  }

  SB.inspector = { init: init, select: select, draw: draw };
})(typeof window !== 'undefined' ? window : globalThis);
