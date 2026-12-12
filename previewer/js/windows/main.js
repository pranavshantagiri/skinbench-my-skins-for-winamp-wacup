/* Main window (275x116) and its windowshade mode (275x14). */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var M = function () { return SB.layout.main; };
  var MS = function () { return SB.layout.mainShade; };

  function size(S) { return S.win.main.shade ? M().shadeSize : M().size; }

  function btn(g, ctx, S, base, el, r) {
    g.spr(ctx, base + (S.isPressed('main', el) ? '.p' : ''), r[0], r[1]);
  }

  function marqueeText(S) {
    var d = S.drag;
    if (d) {
      if (d.kind === 'volume') return 'VOLUME: ' + Math.round(S.volume * 100) + '%';
      if (d.kind === 'balance') {
        var b = Math.round(Math.abs(S.balance) * 100);
        return 'BALANCE: ' + (b === 0 ? 'CENTER' : b + '% ' + (S.balance < 0 ? 'LEFT' : 'RIGHT'));
      }
      if (d.kind === 'seek') {
        var dur = S.duration();
        return 'SEEK TO: ' + SB.util.fmtTime(d.value * dur) + '/' + SB.util.fmtTime(dur) + ' (' + Math.round(d.value * 100) + '%)';
      }
      if (d.kind === 'eq') return 'EQ: ' + d.label + ' ' + (d.value > 0 ? '+' : '') + d.value.toFixed(1) + ' DB';
    }
    return (S.current + 1) + '. ' + S.trackTitle() + ' (' + SB.util.fmtTime(S.duration()) + ')';
  }

  function timeParts(S) {
    var dur = S.duration(), t = S.remaining ? Math.max(0, dur - S.time) : S.time;
    t = Math.floor(t);
    var m = Math.min(99, Math.floor(t / 60)), s = t % 60;
    return [Math.floor(m / 10), m % 10, Math.floor(s / 10), s % 10];
  }

  function drawNormal(ctx, g, S, now) {
    var L = M(), active = S.isActive('main'), playing = S.play !== 'stop';
    g.spr(ctx, 'main.bg', 0, 0);
    g.spr(ctx, active ? 'title.active' : 'title.inactive', 0, 0);
    btn(g, ctx, S, 'title.options', 'options', L.options);
    btn(g, ctx, S, 'title.min', 'minimize', L.minimize);
    btn(g, ctx, S, 'title.shade', 'shade', L.shade);
    btn(g, ctx, S, 'title.close', 'close', L.close);

    // clutterbar
    g.spr(ctx, 'clutter.bg', L.clutter[0], L.clutter[1]);
    [['o', 'clutterO'], ['a', 'clutterA'], ['i', 'clutterI'], ['d', 'clutterD'], ['v', 'clutterV']].forEach(function (c) {
      if (S.isPressed('main', c[1]) || S.clutter[c[0]]) g.spr(ctx, 'clutter.' + c[0] + '.p', L[c[1]][0], L[c[1]][1]);
    });

    // play state indicator
    var pp = { play: 'pp.play', pause: 'pp.pause', stop: 'pp.stop' }[S.play];
    g.spr(ctx, pp, L.playpaus[0], L.playpaus[1]);
    if (S.play === 'play') g.spr(ctx, 'pp.working', L.work[0], L.work[1]);

    // mono / stereo
    g.spr(ctx, playing && !S.stereo ? 'mono.on' : 'mono.off', L.mono[0], L.mono[1]);
    g.spr(ctx, playing && S.stereo ? 'stereo.on' : 'stereo.off', L.stereo[0], L.stereo[1]);

    // time
    var blinkOff = S.play === 'pause' && !S.freeze && Math.floor(now / L.blinkMs) % 2 === 1;
    if (playing && !blinkOff) {
      var ex = g.model.digitsEx, p = ex ? 'numx.' : 'num.';
      var parts = timeParts(S);
      for (var i = 0; i < 4; i++) g.spr(ctx, p + parts[i], L.digitX[i], L.digitY);
      if (ex) g.spr(ctx, S.remaining ? 'numx.minus' : 'numx.blank', L.minus[0], L.minus[1]);
      else if (S.remaining) g.spr(ctx, 'num.minus', L.minusSlice[0], L.minusSlice[1]);
    }

    // marquee
    var txt = marqueeText(S).toUpperCase();
    var maxChars = Math.floor(L.marquee[2] / 5);
    if (S.drag || txt.length <= maxChars) g.text(ctx, txt, L.marquee[0], L.marquee[1], L.marquee[2]);
    else {
      var loop = txt + L.marqueeSep;
      var off = S.freeze ? 0 : (Math.floor(now / L.marqueeStepMs) * 5) % (loop.length * 5);
      g.text(ctx, loop, L.marquee[0], L.marquee[1], L.marquee[2], off, true);
    }
    if (playing) {
      var kb = String(S.kbps), kh = String(S.khz);
      while (kb.length < 3) kb = ' ' + kb;
      g.text(ctx, kb.slice(-3), L.kbps[0], L.kbps[1]);
      g.text(ctx, kh.slice(-2), L.khz[0], L.khz[1]);
    }

    SB.vis.drawMain(ctx, g, L.vis, S);

    // seek bar
    g.spr(ctx, 'pos.track', L.posbar[0], L.posbar[1]);
    if (playing) {
      var dur = S.duration();
      var p0 = S.drag && S.drag.kind === 'seek' ? S.drag.value : (dur ? S.time / dur : 0);
      var T = L.posThumb;
      g.spr(ctx, S.drag && S.drag.kind === 'seek' || S.showAllPressed ? 'pos.thumb.p' : 'pos.thumb', T.x0 + Math.round(SB.util.clamp(p0, 0, 1) * T.travel), T.y);
    }
    // volume
    var vT = L.volThumb;
    g.spr(ctx, 'vol.' + Math.round(S.volume * 27), L.volume[0], L.volume[1]);
    g.spr(ctx, S.drag && S.drag.kind === 'volume' || S.showAllPressed ? 'vol.thumb.p' : 'vol.thumb', vT.x0 + Math.round(S.volume * vT.travel), vT.y);
    // balance
    var bT = L.balThumb;
    g.spr(ctx, 'bal.' + Math.round(Math.abs(S.balance) * 27), L.balance[0], L.balance[1]);
    g.spr(ctx, S.drag && S.drag.kind === 'balance' || S.showAllPressed ? 'bal.thumb.p' : 'bal.thumb', bT.x0 + Math.round((S.balance + 1) / 2 * bT.travel), bT.y);

    // transport
    ['prev', 'play', 'pause', 'stop', 'next', 'eject'].forEach(function (b) { btn(g, ctx, S, 'cb.' + b, b, L[b]); });
    // toggles
    var tog = function (base, el, on, r) { g.spr(ctx, base + (on ? '.on' : '.off') + (S.isPressed('main', el) ? '.p' : ''), r[0], r[1]); };
    tog('shuffle', 'shuffle', S.shuffle, L.shuffle);
    tog('repeat', 'repeat', S.repeat, L.repeat);
    tog('eqbtn', 'eqToggle', S.win.eq.visible, L.eqToggle);
    tog('plbtn', 'plToggle', S.win.pl.visible, L.plToggle);
  }

  function drawShade(ctx, g, S) {
    var L = MS(), active = S.isActive('main'), playing = S.play !== 'stop';
    g.spr(ctx, active ? 'shade.active' : 'shade.inactive', 0, 0);
    btn(g, ctx, S, 'title.options', 'options', L.options);
    btn(g, ctx, S, 'title.min', 'minimize', L.minimize);
    btn(g, ctx, S, 'shade.unshade', 'unshade', L.unshade);
    btn(g, ctx, S, 'title.close', 'close', L.close);
    SB.vis.drawMini(ctx, g, L.vis, S);
    if (playing) {
      var dur = S.duration(), p = S.drag && S.drag.kind === 'seek' ? S.drag.value : (dur ? S.time / dur : 0);
      p = SB.util.clamp(p, 0, 1);
      g.spr(ctx, 'shade.seek.track', L.seek[0], L.seek[1]);
      var T = L.seekThumb;
      g.spr(ctx, p < 1 / 3 ? 'shade.seek.l' : p > 2 / 3 ? 'shade.seek.r' : 'shade.seek.m', T.x0 + Math.round(p * T.travel), T.y);
      var parts = timeParts(S);
      if (S.remaining) g.text(ctx, '-', L.timeMinus[0], L.timeY);
      for (var i = 0; i < 4; i++) g.text(ctx, String(parts[i]), L.timeX[i], L.timeY);
    }
  }

  function draw(ctx, g, S, now) {
    if (S.win.main.shade) drawShade(ctx, g, S); else drawNormal(ctx, g, S, now);
  }

  // ---- interaction
  function toggleShade(S) { S.win.main.shade = !S.win.main.shade; S.changed(); }

  function slider(kind, r, fn) {
    return {
      id: kind, r: r, cursor: kind === 'seek' ? 'posbar' : 'volbal', kind: 'slider',
      down: function (p, S) { S.drag = { kind: kind, value: fn(p, S) }; },
      move: function (p, S) { S.drag.value = fn(p, S); },
      up: function (p, S) {
        if (kind === 'seek') S.seek(S.drag.value);
        S.drag = null;
      }
    };
  }

  function transport(S) {
    return {
      prev: function () { S.step(-1); },
      play: function () { S.doPlay(); },
      pause: function () { S.doPause(); },
      stop: function () { S.doStop(); },
      next: function () { S.step(1); },
      eject: function () { SB.bus.emit('ui:open'); }
    };
  }

  function widgets(S) {
    var L = M(), out = [], T = transport(S);
    var B = function (id, r, cursor, click) { out.push({ id: id, r: r, cursor: cursor, kind: 'button', click: click }); };
    if (S.win.main.shade) {
      var LS = MS();
      out.push({ id: 'title', r: LS.title, cursor: 'wsnormal', kind: 'drag', dbl: function () { toggleShade(S); } });
      B('options', LS.options, 'mmenu');
      B('minimize', LS.minimize, 'wsmin');
      B('unshade', LS.unshade, 'wswinbut', function () { toggleShade(S); });
      B('close', LS.close, 'wsclose');
      ['prev', 'play', 'pause', 'stop', 'next', 'eject'].forEach(function (b) { B(b, LS[b], 'wsnormal', T[b]); });
      var sT = LS.seekThumb;
      if (S.play !== 'stop') out.push(slider('seek', LS.seek, function (p) { return SB.util.clamp((p.x - sT.x0 - 1) / sT.travel, 0, 1); }));
      out.push({ id: 'vis', r: LS.vis, cursor: 'wsnormal', kind: 'button', click: function () { SB.vis.cycleMode(S); } });
      return out;
    }
    out.push({ id: 'bg', r: L.bg, cursor: 'normal', kind: 'drag' });
    out.push({ id: 'title', r: L.title, cursor: 'titlebar', kind: 'drag', dbl: function () { toggleShade(S); } });
    B('options', L.options, 'mainmenu');
    B('minimize', L.minimize, 'min');
    B('shade', L.shade, 'winbut', function () { toggleShade(S); });
    B('close', L.close, 'close');
    B('clutterO', L.clutterO, 'normal');
    B('clutterA', L.clutterA, 'normal', function () { S.clutter.a = !S.clutter.a; });
    B('clutterI', L.clutterI, 'normal');
    B('clutterD', L.clutterD, 'normal', function () { S.clutter.d = !S.clutter.d; });
    B('clutterV', L.clutterV, 'normal');
    ['prev', 'play', 'pause', 'stop', 'next', 'eject'].forEach(function (b) { B(b, L[b], 'normal', T[b]); });
    B('shuffle', L.shuffle, 'normal', function () { S.shuffle = !S.shuffle; });
    B('repeat', L.repeat, 'normal', function () { S.repeat = !S.repeat; });
    B('eqToggle', L.eqToggle, 'normal', function () { S.win.eq.visible = !S.win.eq.visible; });
    B('plToggle', L.plToggle, 'normal', function () { S.win.pl.visible = !S.win.pl.visible; });
    out.push({ id: 'vis', r: L.vis, cursor: 'normal', kind: 'button', click: function (ev) {
      if (ev && ev.shiftKey && S.visMode === 'osc') S.oscStyle = { dots: 'lines', lines: 'solid', solid: 'dots' }[S.oscStyle];
      else SB.vis.cycleMode(S);
    } });
    out.push({ id: 'time', r: L.timeArea, cursor: 'normal', kind: 'button', click: function () { S.remaining = !S.remaining; } });
    out.push({ id: 'marquee', r: L.marquee, cursor: 'songname', kind: 'drag' });
    var pT = L.posThumb, vT = L.volThumb, bT = L.balThumb;
    if (S.play !== 'stop') out.push(slider('seek', L.posbar, function (p) { return SB.util.clamp((p.x - pT.x0 - pT.w / 2) / pT.travel, 0, 1); }));
    out.push(slider('volume', L.volume, function (p, S2) { S2.setVolume((p.x - vT.x0 - vT.w / 2) / vT.travel); return S2.volume; }));
    out.push(slider('balance', L.balance, function (p, S2) { S2.setBalance(((p.x - bT.x0 - bT.w / 2) / bT.travel) * 2 - 1); return S2.balance; }));
    return out;
  }

  SB.win = SB.win || {};
  SB.win.main = { key: 'main', size: size, draw: draw, widgets: widgets, marqueeText: marqueeText };
})(typeof window !== 'undefined' ? window : globalThis);
