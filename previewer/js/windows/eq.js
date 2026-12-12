/* Equalizer window (275x116) and its shade mode (eq_ex.bmp, 275x14). */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var E = function () { return SB.layout.eq; };
  var clamp = SB.util.clamp;

  function size(S) { return S.win.eq.shade ? E().shadeSize : E().size; }

  function frameFor(db) { return clamp(Math.round((db + 12) / 24 * 27), 0, 27); }
  function thumbY(db) { return Math.round((12 - db) / 24 * E().thumbTravel); }
  function graphY(db) { return clamp(Math.round((12 - db) / 24 * E().graphRange), 0, E().graphRange); }

  // Natural cubic spline through the 10 band values, sampled at every graph column.
  function curve(values, width) {
    var n = values.length, xs = [], i;
    for (i = 0; i < n; i++) xs.push(i * (width - 1) / (n - 1));
    var a = values.slice(), b = [], c = [], d = [], h = [], al = [], l = [], mu = [], z = [];
    for (i = 0; i < n - 1; i++) h[i] = xs[i + 1] - xs[i];
    for (i = 1; i < n - 1; i++) al[i] = 3 / h[i] * (a[i + 1] - a[i]) - 3 / h[i - 1] * (a[i] - a[i - 1]);
    l[0] = 1; mu[0] = 0; z[0] = 0;
    for (i = 1; i < n - 1; i++) {
      l[i] = 2 * (xs[i + 1] - xs[i - 1]) - h[i - 1] * mu[i - 1];
      mu[i] = h[i] / l[i];
      z[i] = (al[i] - h[i - 1] * z[i - 1]) / l[i];
    }
    l[n - 1] = 1; z[n - 1] = 0; c[n - 1] = 0;
    for (var j = n - 2; j >= 0; j--) {
      c[j] = z[j] - mu[j] * c[j + 1];
      b[j] = (a[j + 1] - a[j]) / h[j] - h[j] * (c[j + 1] + 2 * c[j]) / 3;
      d[j] = (c[j + 1] - c[j]) / (3 * h[j]);
    }
    var out = [];
    for (var x = 0; x < width; x++) {
      var k = Math.min(n - 2, Math.floor(x / h[0]));
      var dx = x - xs[k];
      out.push(a[k] + b[k] * dx + c[k] * dx * dx + d[k] * dx * dx * dx);
    }
    return out;
  }

  function drawGraph(ctx, g, S) {
    var L = E(), r = L.graph;
    g.spr(ctx, 'eq.graph', r[0], r[1]);
    g.spr(ctx, 'eq.preampline', r[0], r[1] + graphY(S.preamp));
    var ys = curve(S.bands, r[2]).map(function (v) { return graphY(clamp(v, -12, 12)); });
    var prev = null;
    for (var x = 0; x < ys.length; x++) {
      var y = ys[x], a = y, b = y;
      if (prev != null) { a = Math.min(prev, y); b = Math.max(prev, y); if (a !== b) { if (prev < y) a++; else b--; } }
      for (var yy = a; yy <= b; yy++) {
        var col = g.graphStrip[yy];
        if (!col) continue;
        ctx.fillStyle = col;
        ctx.fillRect(r[0] + x, r[1] + yy, 1, 1);
      }
      prev = y;
    }
  }

  function sliders(S) {
    var L = E(), list = [{ id: 'preamp', x: L.preampX, value: S.preamp, label: 'PREAMP' }];
    for (var i = 0; i < 10; i++) list.push({ id: 'band' + i, x: L.bandX0 + L.bandStep * i, value: S.bands[i], label: L.bands[i] + 'HZ', index: i });
    return list;
  }

  function draw(ctx, g, S) {
    var L = E(), active = S.isActive('eq');
    if (S.win.eq.shade) return drawShade(ctx, g, S, active);
    g.spr(ctx, 'eq.bg', 0, 0);
    g.spr(ctx, active ? 'eq.title.active' : 'eq.title.inactive', 0, 0);
    if (S.isPressed('eq', 'close')) g.spr(ctx, 'eq.close.p', L.close[0], L.close[1]);
    if (S.isPressed('eq', 'shade')) g.spr(ctx, 'eqs.shade.p', L.shade[0], L.shade[1]);
    var st = function (on, id) { return (on ? 'on' : 'off') + (S.isPressed('eq', id) ? '.p' : ''); };
    g.spr(ctx, 'eq.on.' + st(S.eqOn, 'on'), L.on[0], L.on[1]);
    g.spr(ctx, 'eq.auto.' + st(S.eqAuto, 'auto'), L.auto[0], L.auto[1]);
    g.spr(ctx, S.isPressed('eq', 'presets') ? 'eq.presets.p' : 'eq.presets', L.presets[0], L.presets[1]);
    drawGraph(ctx, g, S);
    sliders(S).forEach(function (s) {
      g.spr(ctx, 'eq.slider.' + frameFor(s.value), s.x, L.sliderY);
      var pressed = (S.drag && S.drag.kind === 'eq' && S.drag.id === s.id) || S.showAllPressed;
      g.spr(ctx, pressed ? 'eq.thumb.p' : 'eq.thumb', s.x + 1, L.sliderY + thumbY(s.value));
    });
  }

  function drawShade(ctx, g, S, active) {
    var L = SB.layout.eqShade;
    g.spr(ctx, active ? 'eqs.active' : 'eqs.inactive', 0, 0);
    var v = L.volume, b = L.balance;
    var vx = v[0] + Math.round(S.volume * (v[2] - 3));
    g.spr(ctx, S.volume < 1 / 3 ? 'eqs.vol.l' : S.volume > 2 / 3 ? 'eqs.vol.r' : 'eqs.vol.m', vx, v[1]);
    var bp = (S.balance + 1) / 2;
    g.spr(ctx, bp < 1 / 3 ? 'eqs.bal.l' : bp > 2 / 3 ? 'eqs.bal.r' : 'eqs.bal.m', b[0] + Math.round(bp * (b[2] - 3)), b[1]);
    if (S.isPressed('eq', 'unshade')) g.spr(ctx, 'eqs.unshade.p', L.unshade[0], L.unshade[1]);
    g.spr(ctx, S.isPressed('eq', 'close') ? 'eqs.close.p' : 'eqs.close', L.close[0], L.close[1]);
  }

  function widgets(S) {
    var L = E(), out = [];
    var toggleShade = function () { S.win.eq.shade = !S.win.eq.shade; };
    if (S.win.eq.shade) {
      var LS = SB.layout.eqShade;
      out.push({ id: 'title', r: LS.title, cursor: 'eqtitle', kind: 'drag', dbl: toggleShade });
      out.push({ id: 'unshade', r: LS.unshade, cursor: 'eqnormal', kind: 'button', click: toggleShade });
      out.push({ id: 'close', r: LS.close, cursor: 'eqclose', kind: 'button', click: function () { S.win.eq.visible = false; } });
      out.push({ id: 'volume', r: LS.volume, cursor: 'eqslid', kind: 'slider',
        down: function (p) { S.setVolume((p.x - LS.volume[0] - 1) / (LS.volume[2] - 3)); S.drag = { kind: 'volume' }; },
        move: function (p) { S.setVolume((p.x - LS.volume[0] - 1) / (LS.volume[2] - 3)); },
        up: function () { S.drag = null; } });
      out.push({ id: 'balance', r: LS.balance, cursor: 'eqslid', kind: 'slider',
        down: function (p) { S.setBalance((p.x - LS.balance[0] - 1) / (LS.balance[2] - 3) * 2 - 1); S.drag = { kind: 'balance' }; },
        move: function (p) { S.setBalance((p.x - LS.balance[0] - 1) / (LS.balance[2] - 3) * 2 - 1); },
        up: function () { S.drag = null; } });
      return out;
    }
    out.push({ id: 'bg', r: L.bg, cursor: 'eqnormal', kind: 'drag' });
    out.push({ id: 'title', r: L.title, cursor: 'eqtitle', kind: 'drag', dbl: toggleShade });
    out.push({ id: 'close', r: L.close, cursor: 'eqclose', kind: 'button', click: function () { S.win.eq.visible = false; } });
    out.push({ id: 'shade', r: L.shade, cursor: 'eqnormal', kind: 'button', click: toggleShade });
    out.push({ id: 'on', r: L.on, cursor: 'eqnormal', kind: 'button', click: function () { S.eqOn = !S.eqOn; } });
    out.push({ id: 'auto', r: L.auto, cursor: 'eqnormal', kind: 'button', click: function () { S.eqAuto = !S.eqAuto; } });
    out.push({ id: 'presets', r: L.presets, cursor: 'eqnormal', kind: 'button', click: function () {
      // cycle a few presets so the graph has something to show
      var P = [[0, 0, 0, 0, 0, 0, 0, 0, 0, 0], [6, 5, 3, 0, -2, -2, 0, 3, 5, 6], [-4, -2, 0, 3, 6, 6, 3, 0, -2, -4], [9, 8, 4, 1, -3, -5, -5, -4, 2, 6], [12, -12, 12, -12, 12, -12, 12, -12, 12, -12]];
      S._preset = ((S._preset || 0) + 1) % P.length;
      S.bands = P[S._preset].slice();
    } });
    sliders(S).forEach(function (s) {
      var set = function (p) {
        var v = 12 - (p.y - L.sliderY - 5.5) / L.thumbTravel * 24;
        v = clamp(Math.round(v * 2) / 2, -12, 12);
        if (s.index != null) S.bands[s.index] = v; else S.preamp = v;
        S.drag = { kind: 'eq', id: s.id, label: s.label, value: v };
      };
      out.push({ id: s.id, r: [s.x, L.sliderY, L.sliderW, L.sliderH], cursor: 'eqslid', kind: 'slider',
        down: set, move: set, up: function () { S.drag = null; } });
    });
    return out;
  }

  SB.win = SB.win || {};
  SB.win.eq = { key: 'eq', size: size, draw: draw, widgets: widgets, curve: curve };
})(typeof window !== 'undefined' ? window : globalThis);
