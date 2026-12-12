/* Pointer routing for the preview. Window canvases ignore pointer events; the
   stage picks the topmost window whose region contains the point, so clicks
   outside a region.txt shape fall through to whatever is underneath. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var S, stage;
  var cur = null;          // active gesture
  var lastClick = { win: null, id: null, t: 0 };
  var cursorUrls = {};

  function inside(r, p) { return p.x >= r[0] && p.y >= r[1] && p.x < r[0] + r[2] && p.y < r[1] + r[3]; }

  function widgetAt(win, p) {
    var list = SB.win[win].widgets(S);
    for (var i = list.length - 1; i >= 0; i--) if (inside(list[i].r, p)) return list[i];
    return null;
  }

  function setCursor(el, name) {
    var url = S.skinCursors && cursorUrls[name];
    el.style.cursor = url ? 'url("' + url + '"), auto' : (name === 'psize' ? 'nwse-resize' : '');
  }

  // Windows glued to `k` (touching edges), followed transitively, for moving docked groups.
  function dockedTo(k) {
    var vis = ['main', 'eq', 'pl'].filter(function (w) { return SB.stage.visible(w) && SB.stage.wins[w].w; });
    var rect = function (w) { var p = S.win[w], W = SB.stage.wins[w]; return [p.x, p.y, W.w, W.h]; };
    var touch = function (a, b) {
      var ra = rect(a), rb = rect(b);
      var hOverlap = ra[0] < rb[0] + rb[2] && rb[0] < ra[0] + ra[2];
      var vOverlap = ra[1] < rb[1] + rb[3] && rb[1] < ra[1] + ra[3];
      return (hOverlap && (ra[1] + ra[3] === rb[1] || rb[1] + rb[3] === ra[1])) ||
        (vOverlap && (ra[0] + ra[2] === rb[0] || rb[0] + rb[2] === ra[0]));
    };
    var set = [k], i = 0;
    while (i < set.length) {
      var a = set[i++];
      vis.forEach(function (b) { if (set.indexOf(b) < 0 && touch(a, b)) set.push(b); });
    }
    return set.slice(1);
  }

  function snap(k, x, y, ignore) {
    var d = SB.layout.snap, W = SB.stage.wins[k], w = W.w, h = W.h;
    var others = ['main', 'eq', 'pl'].filter(function (o) { return o !== k && ignore.indexOf(o) < 0 && SB.stage.visible(o) && SB.stage.wins[o].w; });
    var bx = null, by = null;
    others.forEach(function (o) {
      var p = S.win[o], ow = SB.stage.wins[o].w, oh = SB.stage.wins[o].h;
      [[p.x, x], [p.x + ow, x], [p.x - w, x], [p.x + ow - w, x]].forEach(function (c) { if (Math.abs(c[0] - x) <= d && (bx == null || Math.abs(c[0] - x) < Math.abs(bx - x))) bx = c[0]; });
      [[p.y, y], [p.y + oh, y], [p.y - h, y], [p.y + oh - h, y]].forEach(function (c) { if (Math.abs(c[0] - y) <= d && (by == null || Math.abs(c[0] - y) < Math.abs(by - y))) by = c[0]; });
    });
    if (Math.abs(x) <= d) bx = 0;
    if (Math.abs(y) <= d) by = 0;
    return [bx == null ? x : bx, by == null ? y : by];
  }

  function onDown(e) {
    if (e.button !== 0) return;
    var hit = SB.stage.pick(e.clientX, e.clientY);
    if (!hit) {
      return;
    }
    e.preventDefault();
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    S.setActive(hit.win);
    var p = { x: hit.x, y: hit.y };
    var wd = widgetAt(hit.win, p);
    if (!wd) { S.changed(); return; }
    var now = performance.now();
    var isDbl = lastClick.win === hit.win && lastClick.id === wd.id && now - lastClick.t < 400;
    lastClick = { win: hit.win, id: wd.id, t: isDbl ? 0 : now };
    cur = { win: hit.win, wd: wd, start: p, cx: e.clientX, cy: e.clientY };
    if (isDbl && wd.dbl) { wd.dbl(p, S, e); cur = null; S.changed(); return; }
    if (wd.kind === 'button' || wd.kind === 'menu') { S.pressed = { win: hit.win, id: wd.id }; S.pressedInside = true; }
    if (wd.kind === 'drag') {
      var glued = hit.win === 'main' ? dockedTo('main') : [];
      cur.orig = {};
      [hit.win].concat(glued).forEach(function (k) { cur.orig[k] = [S.win[k].x, S.win[k].y]; });
      cur.glued = glued;
    }
    if (wd.down) wd.down(p, S, e);
    S.changed();
  }

  function onMove(e) {
    if (!cur) {
      var hit = SB.stage.pick(e.clientX, e.clientY);
      var wd = hit && widgetAt(hit.win, hit);
      setCursor(e.currentTarget, wd ? wd.cursor : null);
      return;
    }
    var p = SB.stage.toWin(cur.win, e.clientX, e.clientY), wd2 = cur.wd;
    if (wd2.kind === 'drag') {
      var sc = SB.stage.scale();
      var dx = Math.round((e.clientX - cur.cx) / sc), dy = Math.round((e.clientY - cur.cy) / sc);
      var o = cur.orig[cur.win];
      var pos = snap(cur.win, Math.max(0, o[0] + dx), Math.max(0, o[1] + dy), cur.glued);
      var ddx = pos[0] - o[0], ddy = pos[1] - o[1];
      Object.keys(cur.orig).forEach(function (k) {
        S.win[k].x = Math.max(0, cur.orig[k][0] + ddx);
        S.win[k].y = Math.max(0, cur.orig[k][1] + ddy);
      });
    } else if (wd2.kind === 'button') {
      S.pressedInside = inside(wd2.r, p);
    }
    if (wd2.move) wd2.move(p, S, e);
    S.changed();
  }

  function onUp(e) {
    if (!cur) return;
    var p = SB.stage.toWin(cur.win, e.clientX, e.clientY), wd = cur.wd;
    if (wd.up) wd.up(p, S, e);
    if (wd.kind === 'button' && inside(wd.r, p) && wd.click) wd.click(e);
    cur = null;
    S.pressed = null;
    S.pressedInside = true;
    S.changed();
  }

  function onWheel(e) {
    var hit = SB.stage.pick(e.clientX, e.clientY);
    if (!hit) return;
    var wd = widgetAt(hit.win, hit);
    if (wd && wd.wheel) { e.preventDefault(); wd.wheel(e.deltaY); S.changed(); return; }
    if (hit.win === 'main' && !e.ctrlKey) {
      e.preventDefault();
      S.setVolume(S.volume + (e.deltaY < 0 ? 0.03 : -0.03));
      S.changed();
    }
  }

  function init(el) {
    S = SB.state; stage = el;
    el.addEventListener('pointerdown', onDown);
    el.addEventListener('pointermove', onMove);
    el.addEventListener('pointerup', onUp);
    el.addEventListener('pointercancel', onUp);
    el.addEventListener('wheel', onWheel, { passive: false });
    el.addEventListener('contextmenu', function (e) { if (SB.stage.pick(e.clientX, e.clientY)) e.preventDefault(); });
  }

  function setCursors(model) {
    Object.keys(cursorUrls).forEach(function (k) { URL.revokeObjectURL(cursorUrls[k]); });
    cursorUrls = {};
    if (!model) return;
    Object.keys(model.cursors).forEach(function (k) {
      var f = model.cursors[k];
      if (/\.cur$/i.test(f.path)) cursorUrls[k] = URL.createObjectURL(new Blob([f.data], { type: 'image/x-icon' }));
    });
  }

  SB.input = { init: init, setCursors: setCursors, dockedTo: dockedTo };
})(typeof window !== 'undefined' ? window : globalThis);
