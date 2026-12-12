/* Window canvases. Each window is drawn at 1x into an offscreen canvas, then
   copied onto its on-screen canvas whose backing store is sized in device
   pixels, with smoothing off (or on, to mimic Windows DPI stretching). */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var KEYS = ['main', 'eq', 'pl'];
  var PAD = 16; // CSS px around the windows

  var st = {
    el: null, g: null,
    zoom: 2, mode: 'css', smooth: false,
    wins: {}
  };

  function dpr() { return root.devicePixelRatio || 1; }

  // CSS px per skin px
  st.scale = function () { return st.mode === 'device' ? st.zoom / dpr() : st.zoom; };
  // device px per skin px
  st.devScale = function () { return st.mode === 'device' ? st.zoom : st.zoom * dpr(); };

  st.init = function (el) {
    st.el = el;
    KEYS.forEach(function (k) {
      var c = document.createElement('canvas');
      c.className = 'win win-' + k;
      c.dataset.win = k;
      el.appendChild(c);
      var off = document.createElement('canvas');
      st.wins[k] = { key: k, canvas: c, ctx: c.getContext('2d'), off: off, octx: off.getContext('2d'), w: 0, h: 0, bw: 0, bh: 0, mask: null };
    });
  };

  st.setSkin = function (g) { st.g = g; };

  function module(k) { return SB.win[k]; }

  st.visible = function (k) { return !!st.g && SB.state.win[k].visible; };

  // Draw one window at 1x, apply region, present.
  function renderWin(k, now) {
    var S = SB.state, W = st.wins[k], g = st.g, mod = module(k);
    var sz = mod.size(S), w = sz[0], h = sz[1];
    if (W.off.width !== w || W.off.height !== h) { W.off.width = w; W.off.height = h; }
    W.w = w; W.h = h;
    var c = W.octx;
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.globalCompositeOperation = 'source-over';
    c.clearRect(0, 0, w, h);
    c.imageSmoothingEnabled = false;
    g.begin(k);
    mod.draw(c, g, S, now);
    W.mask = S.regionOn ? g.mask(k, S.win[k].shade, w, h, S.regionRule) : null;
    if (W.mask) {
      c.globalCompositeOperation = 'destination-in';
      c.drawImage(W.mask.canvas, 0, 0);
      c.globalCompositeOperation = 'source-over';
    }
    present(W);
  }

  function present(W) {
    var S = SB.state, ds = st.devScale(), d = dpr();
    var bw = Math.max(1, Math.round(W.w * ds)), bh = Math.max(1, Math.round(W.h * ds));
    var cv = W.canvas;
    if (cv.width !== bw || cv.height !== bh) { cv.width = bw; cv.height = bh; }
    cv.style.width = (bw / d) + 'px';
    cv.style.height = (bh / d) + 'px';
    var pos = S.win[W.key], sc = st.scale();
    // snap the window origin to whole device pixels
    cv.style.left = (Math.round((PAD + pos.x * sc) * d) / d) + 'px';
    cv.style.top = (Math.round((PAD + pos.y * sc) * d) / d) + 'px';
    W.bw = bw; W.bh = bh;
    var ctx = W.ctx;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, bw, bh);
    ctx.imageSmoothingEnabled = !!st.smooth;
    if (st.smooth) ctx.imageSmoothingQuality = 'low';
    ctx.drawImage(W.off, 0, 0, W.w, W.h, 0, 0, bw, bh);
    overlays(W, ctx, bw / W.w, bh / W.h);
  }

  function overlays(W, ctx, sx, sy) {
    var S = SB.state, lw = Math.max(1, Math.round(dpr()));
    if (S.regionOutline && W.mask) {
      ctx.save();
      ctx.strokeStyle = '#00e5ff'; ctx.lineWidth = lw;
      W.mask.polys.forEach(function (poly) {
        ctx.beginPath();
        poly.forEach(function (p, i) { var x = p[0] * sx, y = p[1] * sy; if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); });
        ctx.closePath(); ctx.stroke();
      });
      ctx.restore();
    }
    if (S.hitAreas) {
      ctx.save();
      ctx.strokeStyle = 'rgba(255,200,0,0.8)'; ctx.lineWidth = 1;
      module(W.key).widgets(S).forEach(function (wd) {
        if (wd.id === 'bg') return;
        ctx.strokeRect(wd.r[0] * sx + 0.5, wd.r[1] * sy + 0.5, wd.r[2] * sx - 1, wd.r[3] * sy - 1);
      });
      ctx.restore();
    }
    var hl = S.highlight;
    if (hl && hl.win === W.key) {
      ctx.save();
      ctx.fillStyle = 'rgba(255, 64, 160, 0.25)';
      ctx.strokeStyle = '#ff40a0'; ctx.lineWidth = Math.max(2, lw * 2);
      hl.rects.forEach(function (r) {
        ctx.fillRect(r[0] * sx, r[1] * sy, r[2] * sx, r[3] * sy);
        ctx.strokeRect(r[0] * sx, r[1] * sy, r[2] * sx, r[3] * sy);
      });
      ctx.restore();
    }
  }

  st.render = function (now) {
    if (!st.g) return;
    var S = SB.state, maxX = 0, maxY = 0, sc = st.scale();
    KEYS.forEach(function (k) {
      var W = st.wins[k];
      if (!st.visible(k)) { W.canvas.style.display = 'none'; W.w = W.h = 0; return; }
      W.canvas.style.display = '';
      renderWin(k, now);
      maxX = Math.max(maxX, S.win[k].x + W.w);
      maxY = Math.max(maxY, S.win[k].y + W.h);
    });
    S.zorder.forEach(function (k, i) { st.wins[k].canvas.style.zIndex = String(i + 1); });
    st.el.style.width = Math.ceil(maxX * sc + PAD * 2) + 'px';
    st.el.style.height = Math.ceil(maxY * sc + PAD * 2) + 'px';
  };

  // Skin-pixel coordinates of a client point relative to a window.
  st.toWin = function (k, cx, cy) {
    var W = st.wins[k], r = W.canvas.getBoundingClientRect();
    return { x: (cx - r.left) / r.width * W.w, y: (cy - r.top) / r.height * W.h };
  };

  // Topmost visible window with an opaque (in-region) pixel at the point.
  st.pick = function (cx, cy) {
    var S = SB.state, order = S.zorder.slice().reverse();
    for (var i = 0; i < order.length; i++) {
      var k = order[i], W = st.wins[k];
      if (!st.visible(k) || !W.w) continue;
      var p = st.toWin(k, cx, cy);
      if (p.x < 0 || p.y < 0 || p.x >= W.w || p.y >= W.h) continue;
      if (W.mask && !W.mask.bits[Math.floor(p.y) * W.w + Math.floor(p.x)]) continue;
      return { win: k, x: p.x, y: p.y };
    }
    return null;
  };

  // Composite all visible windows (as presented) into one PNG.
  st.exportCanvas = function (bg) {
    var S = SB.state, ds = st.devScale(), minX = 1e9, minY = 1e9, maxX = 0, maxY = 0;
    KEYS.forEach(function (k) {
      var W = st.wins[k];
      if (!st.visible(k) || !W.w) return;
      minX = Math.min(minX, S.win[k].x); minY = Math.min(minY, S.win[k].y);
      maxX = Math.max(maxX, S.win[k].x + W.w); maxY = Math.max(maxY, S.win[k].y + W.h);
    });
    if (maxX <= minX) return null;
    var out = document.createElement('canvas');
    out.width = Math.round((maxX - minX) * ds); out.height = Math.round((maxY - minY) * ds);
    var ctx = out.getContext('2d');
    if (bg) { ctx.fillStyle = bg; ctx.fillRect(0, 0, out.width, out.height); }
    S.zorder.forEach(function (k) {
      var W = st.wins[k];
      if (!st.visible(k) || !W.w) return;
      ctx.drawImage(W.canvas, Math.round((S.win[k].x - minX) * ds), Math.round((S.win[k].y - minY) * ds));
    });
    return out;
  };

  st.dpr = dpr;
  SB.stage = st;
})(typeof window !== 'undefined' ? window : globalThis);
