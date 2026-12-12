/* Playlist editor: tiled frame, resizable in 25x29 steps, fake track list. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var P = function () { return SB.layout.pl; };
  var clamp = SB.util.clamp;

  function dims(S) { return P().size(S.win.pl.a, S.win.pl.b); }
  function size(S) { var d = dims(S); return S.win.pl.shade ? [d[0], P().shadeH] : d; }

  function visibleRows(S) { var r = P().rects(dims(S)[0], dims(S)[1]).list; return Math.max(1, Math.floor(r[3] / P().rowH)); }
  function maxScroll(S) { return Math.max(0, S.tracks.length - visibleRows(S)); }

  function draw(ctx, g, S) {
    var d = dims(S), W = d[0], H = d[1], active = S.isActive('pl'), st = active ? 'active' : 'inactive';
    if (S.win.pl.shade) return drawShade(ctx, g, S, W, active);
    var R = P().rects(W, H);
    // top row
    g.tile(ctx, 'pl.tfill.' + st, R.top[0], 0, R.top[2], 20);
    g.spr(ctx, 'pl.title.' + st, R.title[0], 0);
    g.spr(ctx, 'pl.tl.' + st, 0, 0);
    g.spr(ctx, 'pl.tr.' + st, R.tr[0], 0);
    if (S.isPressed('pl', 'close')) g.spr(ctx, 'pl.close.p', R.close[0], R.close[1]);
    if (S.isPressed('pl', 'shade')) g.spr(ctx, 'pl.shade.p', R.shade[0], R.shade[1]);
    // sides
    g.tile(ctx, 'pl.left', R.left[0], R.left[1], 12, R.left[3]);
    g.tile(ctx, 'pl.right', R.right[0], R.right[1], 20, R.right[3]);
    // bottom
    g.tile(ctx, 'pl.bfill', 125, H - 38, W - 275, 38);
    if (R.vis) g.spr(ctx, 'pl.vis', R.vis[0], R.vis[1]);
    g.spr(ctx, 'pl.bl', R.bl[0], R.bl[1]);
    g.spr(ctx, 'pl.br', R.br[0], R.br[1]);

    drawList(ctx, g, S, R.list);

    // scroll thumb
    var ms = maxScroll(S), travel = R.scroll[3] - 18;
    var ty = R.scroll[1] + (ms ? Math.round(S.scroll / ms * travel) : 0);
    var thumbPressed = (S.drag && S.drag.kind === 'plscroll') || S.showAllPressed;
    g.spr(ctx, thumbPressed ? 'pl.thumb.p' : 'pl.thumb', R.scroll[0], ty);

    // info text in the bottom-right block
    var sel = 0, total = 0;
    S.tracks.forEach(function (t, i) { total += t.len; if (S.selected[i]) sel += t.len; });
    g.text(ctx, SB.util.fmtTime(sel) + '/' + SB.util.fmtTime(total), R.info[0], R.info[1], 90);
    if (S.play !== 'stop') {
      var t = S.remaining ? '-' + SB.util.fmtTime(S.duration() - S.time) : SB.util.fmtTime(S.time);
      while (t.length < 5) t = ' ' + t;
      g.text(ctx, t, R.miniTime[0], R.miniTime[1]);
    }

    if (S.plMenu) drawMenu(ctx, g, S, R);
  }

  function drawList(ctx, g, S, r) {
    var pe = g.model.pledit, rowH = P().rowH;
    ctx.save();
    ctx.beginPath(); ctx.rect(r[0], r[1], r[2], r[3]); ctx.clip();
    ctx.fillStyle = pe.colors.normalbg;
    ctx.fillRect(r[0], r[1], r[2], r[3]);
    ctx.font = P().fontPx + 'px "' + pe.font.replace(/"/g, '') + '", Arial, sans-serif';
    ctx.textBaseline = 'alphabetic';
    var rows = Math.ceil(r[3] / rowH);
    for (var i = 0; i < rows; i++) {
      var idx = S.scroll + i, t = S.tracks[idx];
      if (!t) break;
      var y = r[1] + i * rowH;
      if (S.selected[idx]) { ctx.fillStyle = pe.colors.selectedbg; ctx.fillRect(r[0], y, r[2], rowH); }
      ctx.fillStyle = idx === S.current ? pe.colors.current : pe.colors.normal;
      var dur = SB.util.fmtTime(t.len), dw = Math.ceil(ctx.measureText(dur).width);
      var label = (idx + 1) + '. ' + S.trackTitle(idx);
      ctx.save();
      ctx.beginPath(); ctx.rect(r[0], y, r[2] - dw - 6, rowH); ctx.clip();
      ctx.fillText(label, r[0] + 2, y + rowH - 3);
      ctx.restore();
      ctx.fillText(dur, r[0] + r[2] - dw - 2, y + rowH - 3);
    }
    ctx.restore();
  }

  function menuGeom(S, R) {
    var name = S.plMenu.name, M = SB.sprites.menus[name];
    var btn = R[name === 'list' ? 'list_' : name];
    var n = M.items.length, top = btn[1] + 18 - n * 18;
    return { M: M, x: btn[0], top: top, n: n, name: name };
  }

  function drawMenu(ctx, g, S, R) {
    var G = menuGeom(S, R);
    g.spr(ctx, 'plm.' + G.name + '.bar', G.x - 3, G.top);
    G.M.items.forEach(function (it, j) {
      g.spr(ctx, 'plm.' + G.name + '.' + it + (S.plMenu.hover === j ? '.h' : ''), G.x, G.top + j * 18);
    });
  }

  function drawShade(ctx, g, S, W, active) {
    var R = P().shadeRects(W);
    g.tile(ctx, 'pls.fill', R.fill[0], 0, R.fill[2], 14);
    g.spr(ctx, 'pls.left', 0, 0);
    g.spr(ctx, active ? 'pls.right.active' : 'pls.right.inactive', R.right[0], 0);
    var title = (S.current + 1) + '. ' + S.trackTitle();
    var dur = SB.util.fmtTime(S.duration());
    var room = W - 75 - R.text[0];
    g.text(ctx, title.toUpperCase(), R.text[0], R.text[1], room - dur.length * 5 - 5);
    g.text(ctx, dur, R.text[0] + room - dur.length * 5, R.text[1]);
    if (S.isPressed('pl', 'close')) g.spr(ctx, 'pl.close.p', R.close[0], R.close[1]);
    if (S.isPressed('pl', 'unshade')) g.spr(ctx, 'pl.shade.p', R.unshade[0], R.unshade[1]);
  }

  function menuAction(S, name, item) {
    var n = S.tracks.length, i;
    if (name === 'sel') {
      if (item === 'all') for (i = 0; i < n; i++) S.selected[i] = true;
      else if (item === 'zero') S.selected = {};
      else if (item === 'inv') { var o = {}; for (i = 0; i < n; i++) if (!S.selected[i]) o[i] = true; S.selected = o; }
    } else if (name === 'rem' && (item === 'sel' || item === 'crop')) {
      var keep = S.tracks.filter(function (t, j) { return item === 'sel' ? !S.selected[j] : S.selected[j]; });
      if (keep.length) { S.tracks = keep; S.selected = {}; S.current = Math.min(S.current, keep.length - 1); S.scroll = Math.min(S.scroll, maxScroll(S)); }
    } else if (name === 'misc' && item === 'sort') {
      var cur = S.tracks[S.current];
      S.tracks.sort(function (a, b) { return (a.artist + a.title).localeCompare(b.artist + b.title); });
      S.current = S.tracks.indexOf(cur); S.selected = {};
    } else if (name === 'add' && item === 'file') {
      SB.bus.emit('ui:openAudio');
    }
  }

  function widgets(S) {
    var d = dims(S), W = d[0], H = d[1], out = [];
    var toggleShade = function () { S.win.pl.shade = !S.win.pl.shade; };
    var close = function () { S.win.pl.visible = false; };
    if (S.win.pl.shade) {
      var RS = P().shadeRects(W);
      out.push({ id: 'title', r: [0, 0, W, 14], cursor: 'pwsnorm', kind: 'drag', dbl: toggleShade });
      out.push({ id: 'unshade', r: RS.unshade, cursor: 'pwinbut', kind: 'button', click: toggleShade });
      out.push({ id: 'close', r: RS.close, cursor: 'pclose', kind: 'button', click: close });
      return out;
    }
    var R = P().rects(W, H);
    out.push({ id: 'bg', r: [0, 0, W, H], cursor: 'pnormal', kind: 'area' });
    out.push({ id: 'title', r: [0, 0, W, 20], cursor: 'ptbar', kind: 'drag', dbl: toggleShade });
    out.push({ id: 'close', r: R.close, cursor: 'pclose', kind: 'button', click: close });
    out.push({ id: 'shade', r: R.shade, cursor: 'pwinbut', kind: 'button', click: toggleShade });
    // track list
    var rowAt = function (p) { return S.scroll + Math.floor((p.y - R.list[1]) / P().rowH); };
    out.push({ id: 'list', r: R.list, cursor: 'pnormal', kind: 'area',
      down: function (p, S2, ev) {
        var i = rowAt(p);
        if (i >= S.tracks.length) { if (!ev.ctrlKey) S.selected = {}; return; }
        if (ev.shiftKey && S._anchor != null) {
          S.selected = {};
          for (var k = Math.min(S._anchor, i); k <= Math.max(S._anchor, i); k++) S.selected[k] = true;
        } else if (ev.ctrlKey || ev.metaKey) { if (S.selected[i]) delete S.selected[i]; else S.selected[i] = true; S._anchor = i; }
        else { S.selected = {}; S.selected[i] = true; S._anchor = i; }
      },
      dbl: function (p) {
        var i = rowAt(p);
        if (i < S.tracks.length) { S.current = i; S.time = 0; if (SB.audio && SB.audio.active()) SB.audio.detach(); S.doPlay(); }
      },
      wheel: function (dy) { S.scroll = clamp(S.scroll + (dy > 0 ? 3 : -3), 0, maxScroll(S)); } });
    // scrollbar
    var scrollTo = function (p) {
      var travel = R.scroll[3] - 18;
      S.scroll = clamp(Math.round((p.y - R.scroll[1] - 9) / travel * maxScroll(S)), 0, maxScroll(S));
    };
    out.push({ id: 'scroll', r: R.scroll, cursor: 'pvscroll', kind: 'slider',
      down: function (p) { S.drag = { kind: 'plscroll' }; scrollTo(p); }, move: scrollTo, up: function () { S.drag = null; } });
    // bottom buttons with popup menus: press opens, release over an item runs it
    ['add', 'rem', 'sel', 'misc', 'list'].forEach(function (name) {
      var r = R[name === 'list' ? 'list_' : name];
      out.push({ id: 'menu-' + name, r: r, cursor: 'pnormal', kind: 'menu',
        down: function () { S.plMenu = { name: name, hover: null }; },
        move: function (p) {
          var G = menuGeom(S, R);
          var j = Math.floor((p.y - G.top) / 18);
          S.plMenu.hover = p.x >= G.x && p.x < G.x + 22 && j >= 0 && j < G.n ? j : null;
        },
        up: function () {
          var m = S.plMenu;
          if (m && m.hover != null) menuAction(S, m.name, SB.sprites.menus[m.name].items[m.hover]);
          S.plMenu = null;
        } });
    });
    // mini transport
    var T = { mprev: function () { S.step(-1); }, mplay: S.doPlay, mpause: S.doPause, mstop: S.doStop, mnext: function () { S.step(1); }, meject: function () { SB.bus.emit('ui:open'); } };
    Object.keys(T).forEach(function (k) { out.push({ id: k, r: R[k], cursor: 'pnormal', kind: 'button', click: T[k] }); });
    // resize grip
    out.push({ id: 'grip', r: R.grip, cursor: 'psize', kind: 'resize',
      down: function (p) { S._rs = { x: p.x, y: p.y, a: S.win.pl.a, b: S.win.pl.b }; },
      move: function (p) {
        var rs = S._rs, L = P();
        S.win.pl.a = Math.max(0, rs.a + Math.round((p.x - rs.x) / L.stepW));
        S.win.pl.b = Math.max(0, rs.b + Math.round((p.y - rs.y) / L.stepH));
        S.scroll = clamp(S.scroll, 0, maxScroll(S));
      },
      up: function () { S._rs = null; } });
    return out;
  }

  SB.win = SB.win || {};
  SB.win.pl = { key: 'pl', size: size, dims: dims, draw: draw, widgets: widgets };
})(typeof window !== 'undefined' ? window : globalThis);
