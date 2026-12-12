/* Source rectangles for every sprite, straight from docs/SKIN-FORMAT.md.
   Destinations live in layout.js. Each sprite names the layout element it is
   drawn into ("el"), which is how the inspector maps a rect to the preview.
   Values marked U are uncertain in the spec and are the ones worth tuning. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  // Expected size, lint level when missing, and fallback.
  var bitmaps = {
    main:     { file: 'main.bmp',     w: 275, h: 116, missing: 'error' },
    titlebar: { file: 'titlebar.bmp', w: 344, h: 87,  missing: 'error' },
    cbuttons: { file: 'cbuttons.bmp', w: 136, h: 36,  missing: 'error' },
    text:     { file: 'text.bmp',     w: 155, h: 18,  missing: 'error' },
    shufrep:  { file: 'shufrep.bmp',  w: 92,  h: 85,  missing: 'warning' },
    posbar:   { file: 'posbar.bmp',   w: 307, h: 10,  missing: 'warning' },
    volume:   { file: 'volume.bmp',   w: 68,  h: 433, missing: 'warning' },
    balance:  { file: 'balance.bmp',  w: 68,  h: 433, missing: 'info', fallback: 'volume' },
    monoster: { file: 'monoster.bmp', w: 58,  h: 24,  missing: 'warning' },
    playpaus: { file: 'playpaus.bmp', w: 42,  h: 9,   missing: 'warning' },
    numbers:  { file: 'numbers.bmp',  w: 99,  h: 13,  missing: 'digits' },
    nums_ex:  { file: 'nums_ex.bmp',  w: 108, h: 13,  missing: 'digits' },
    eqmain:   { file: 'eqmain.bmp',   w: 275, h: 315, missing: 'warning' },
    eq_ex:    { file: 'eq_ex.bmp',    w: 275, h: 56,  missing: 'info' },
    pledit:   { file: 'pledit.bmp',   w: 280, h: 186, missing: 'warning' }
  };

  var defs = {};
  // id, bitmap, x, y, w, h, layout element, flags
  function S(id, bmp, x, y, w, h, el, extra) {
    var d = { id: id, bmp: bmp, x: x, y: y, w: w, h: h, el: el || null };
    if (extra) for (var k in extra) d[k] = extra[k];
    defs[id] = d;
  }
  var U = { u: true };

  // main.bmp
  S('main.bg', 'main', 0, 0, 275, 116, 'main.bg');

  // titlebar.bmp
  S('title.active', 'titlebar', 27, 0, 275, 14, 'main.title');
  S('title.inactive', 'titlebar', 27, 15, 275, 14, 'main.title');
  S('title.options', 'titlebar', 0, 0, 9, 9, 'main.options');
  S('title.options.p', 'titlebar', 0, 9, 9, 9, 'main.options');
  S('title.min', 'titlebar', 9, 0, 9, 9, 'main.minimize');
  S('title.min.p', 'titlebar', 9, 9, 9, 9, 'main.minimize');
  S('title.close', 'titlebar', 18, 0, 9, 9, 'main.close');
  S('title.close.p', 'titlebar', 18, 9, 9, 9, 'main.close');
  S('title.shade', 'titlebar', 0, 18, 9, 9, 'main.shade');
  S('title.shade.p', 'titlebar', 9, 18, 9, 9, 'main.shade');
  S('shade.active', 'titlebar', 27, 29, 275, 14, 'mainShade.title');
  S('shade.inactive', 'titlebar', 27, 42, 275, 14, 'mainShade.title');
  S('shade.unshade', 'titlebar', 0, 27, 9, 9, 'mainShade.unshade');
  S('shade.unshade.p', 'titlebar', 9, 27, 9, 9, 'mainShade.unshade');
  S('shade.seek.track', 'titlebar', 0, 36, 17, 7, 'mainShade.seek', U);
  S('shade.seek.l', 'titlebar', 17, 36, 3, 7, 'mainShade.seek', U);
  S('shade.seek.m', 'titlebar', 20, 36, 3, 7, 'mainShade.seek', U);
  S('shade.seek.r', 'titlebar', 23, 36, 3, 7, 'mainShade.seek', U);
  S('clutter.bg', 'titlebar', 304, 0, 8, 43, 'main.clutter');
  S('clutter.bg.off', 'titlebar', 312, 0, 8, 43, 'main.clutter');
  S('clutter.o.p', 'titlebar', 304, 47, 8, 8, 'main.clutterO');
  S('clutter.a.p', 'titlebar', 312, 55, 8, 7, 'main.clutterA');
  S('clutter.i.p', 'titlebar', 320, 62, 8, 7, 'main.clutterI');
  S('clutter.d.p', 'titlebar', 328, 69, 8, 8, 'main.clutterD');
  S('clutter.v.p', 'titlebar', 336, 77, 8, 7, 'main.clutterV');

  // cbuttons.bmp
  [['prev', 0, 23], ['play', 23, 23], ['pause', 46, 23], ['stop', 69, 23], ['next', 92, 22]].forEach(function (b) {
    S('cb.' + b[0], 'cbuttons', b[1], 0, b[2], 18, 'main.' + b[0]);
    S('cb.' + b[0] + '.p', 'cbuttons', b[1], 18, b[2], 18, 'main.' + b[0]);
  });
  S('cb.eject', 'cbuttons', 114, 0, 22, 16, 'main.eject');
  S('cb.eject.p', 'cbuttons', 114, 16, 22, 16, 'main.eject');

  // shufrep.bmp: rows off / off pressed / on / on pressed
  ['off', 'off.p', 'on', 'on.p'].forEach(function (st, i) {
    S('repeat.' + st, 'shufrep', 0, i * 15, 28, 15, 'main.repeat');
    S('shuffle.' + st, 'shufrep', 28, i * 15, 47, 15, 'main.shuffle');
  });
  S('eqbtn.off', 'shufrep', 0, 61, 23, 12, 'main.eqToggle');
  S('eqbtn.on', 'shufrep', 0, 73, 23, 12, 'main.eqToggle');
  S('eqbtn.off.p', 'shufrep', 46, 61, 23, 12, 'main.eqToggle');
  S('eqbtn.on.p', 'shufrep', 46, 73, 23, 12, 'main.eqToggle');
  S('plbtn.off', 'shufrep', 23, 61, 23, 12, 'main.plToggle');
  S('plbtn.on', 'shufrep', 23, 73, 23, 12, 'main.plToggle');
  S('plbtn.off.p', 'shufrep', 69, 61, 23, 12, 'main.plToggle');
  S('plbtn.on.p', 'shufrep', 69, 73, 23, 12, 'main.plToggle');

  // posbar.bmp
  S('pos.track', 'posbar', 0, 0, 248, 10, 'main.posbar');
  S('pos.thumb', 'posbar', 248, 0, 29, 10, 'main.posbar');
  S('pos.thumb.p', 'posbar', 278, 0, 29, 10, 'main.posbar');

  // volume.bmp / balance.bmp: 28 frames, drawn 13 high
  for (var i = 0; i < 28; i++) {
    S('vol.' + i, 'volume', 0, 15 * i, 68, 15, 'main.volume', { frame: true, drawH: 13 });
    S('bal.' + i, 'balance', 9, 15 * i, 38, 15, 'main.balance', { frame: true, drawH: 13 });
  }
  S('vol.thumb', 'volume', 15, 422, 14, 11, 'main.volume', U);
  S('vol.thumb.p', 'volume', 0, 422, 14, 11, 'main.volume', U);
  S('bal.thumb', 'balance', 15, 422, 14, 11, 'main.balance', U);
  S('bal.thumb.p', 'balance', 0, 422, 14, 11, 'main.balance', U);

  // monoster.bmp
  S('stereo.on', 'monoster', 0, 0, 29, 12, 'main.stereo');
  S('stereo.off', 'monoster', 0, 12, 29, 12, 'main.stereo');
  S('mono.on', 'monoster', 29, 0, 27, 12, 'main.mono');
  S('mono.off', 'monoster', 29, 12, 27, 12, 'main.mono');

  // playpaus.bmp
  S('pp.play', 'playpaus', 0, 0, 9, 9, 'main.playpaus');
  S('pp.pause', 'playpaus', 9, 0, 9, 9, 'main.playpaus');
  S('pp.stop', 'playpaus', 18, 0, 9, 9, 'main.playpaus');
  S('pp.notworking', 'playpaus', 36, 0, 3, 9, 'main.work', U);
  S('pp.working', 'playpaus', 39, 0, 3, 9, 'main.work', U);

  // numbers.bmp / nums_ex.bmp
  for (var d = 0; d < 10; d++) {
    S('num.' + d, 'numbers', 9 * d, 0, 9, 13, 'main.digits');
    S('numx.' + d, 'nums_ex', 9 * d, 0, 9, 13, 'main.digits');
  }
  S('num.blank', 'numbers', 90, 0, 9, 13, 'main.digits');
  S('num.minus', 'numbers', 20, 6, 5, 1, 'main.minusSlice', U);
  S('numx.blank', 'nums_ex', 90, 0, 9, 13, 'main.digits');
  S('numx.minus', 'nums_ex', 99, 0, 9, 13, 'main.minus', U);

  // eqmain.bmp
  S('eq.bg', 'eqmain', 0, 0, 275, 116, 'eq.bg');
  S('eq.title.active', 'eqmain', 0, 134, 275, 14, 'eq.title');
  S('eq.title.inactive', 'eqmain', 0, 149, 275, 14, 'eq.title');
  S('eq.close.p', 'eqmain', 0, 116, 9, 9, 'eq.close', U);
  ['off', 'on', 'off.p', 'on.p'].forEach(function (st, i) {
    S('eq.on.' + st, 'eqmain', [10, 69, 128, 187][i], 119, 26, 12, 'eq.on');
    S('eq.auto.' + st, 'eqmain', [36, 95, 154, 213][i], 119, 32, 12, 'eq.auto');
  });
  S('eq.presets', 'eqmain', 224, 164, 44, 12, 'eq.presets');
  S('eq.presets.p', 'eqmain', 224, 176, 44, 12, 'eq.presets');
  S('eq.thumb', 'eqmain', 0, 164, 11, 11, 'eq.sliders');
  S('eq.thumb.p', 'eqmain', 0, 176, 11, 11, 'eq.sliders');
  for (var k = 0; k < 28; k++) {
    S('eq.slider.' + k, 'eqmain', 13 + (k % 14) * 15, 164 + Math.floor(k / 14) * 65, 14, 63, 'eq.sliders', { frame: true });
  }
  S('eq.graph', 'eqmain', 0, 294, 113, 19, 'eq.graph');
  S('eq.graph.strip', 'eqmain', 115, 294, 1, 19, 'eq.graph');
  S('eq.preampline', 'eqmain', 0, 314, 113, 1, 'eq.graph');

  // eq_ex.bmp (shade mode)
  S('eqs.active', 'eq_ex', 0, 0, 275, 14, 'eqShade.title');
  S('eqs.inactive', 'eq_ex', 0, 15, 275, 14, 'eqShade.title');
  S('eqs.vol.l', 'eq_ex', 1, 30, 3, 7, 'eqShade.volume', U);
  S('eqs.vol.m', 'eq_ex', 4, 30, 3, 7, 'eqShade.volume', U);
  S('eqs.vol.r', 'eq_ex', 7, 30, 3, 7, 'eqShade.volume', U);
  S('eqs.bal.l', 'eq_ex', 11, 30, 3, 7, 'eqShade.balance', U);
  S('eqs.bal.m', 'eq_ex', 14, 30, 3, 7, 'eqShade.balance', U);
  S('eqs.bal.r', 'eq_ex', 17, 30, 3, 7, 'eqShade.balance', U);
  S('eqs.unshade.p', 'eq_ex', 1, 38, 9, 9, 'eqShade.unshade', U);
  S('eqs.shade.p', 'eq_ex', 1, 47, 9, 9, 'eq.shade', U);
  S('eqs.close', 'eq_ex', 11, 38, 9, 9, 'eqShade.close', U);
  S('eqs.close.p', 'eq_ex', 11, 47, 9, 9, 'eqShade.close', U);

  // pledit.bmp
  ['active', 'inactive'].forEach(function (st, i) {
    var y = i * 21;
    S('pl.tl.' + st, 'pledit', 0, y, 25, 20, 'pl.tl');
    S('pl.title.' + st, 'pledit', 26, y, 100, 20, 'pl.title');
    S('pl.tfill.' + st, 'pledit', 127, y, 25, 20, 'pl.tfill');
    S('pl.tr.' + st, 'pledit', 153, y, 25, 20, 'pl.tr');
  });
  S('pl.left', 'pledit', 0, 42, 12, 29, 'pl.left');
  S('pl.right', 'pledit', 31, 42, 20, 29, 'pl.right');
  S('pl.bl', 'pledit', 0, 72, 125, 38, 'pl.bl');
  S('pl.br', 'pledit', 126, 72, 150, 38, 'pl.br');
  S('pl.bfill', 'pledit', 179, 0, 25, 38, 'pl.bfill');
  S('pl.vis', 'pledit', 205, 0, 75, 38, 'pl.vis');
  S('pl.thumb', 'pledit', 52, 53, 8, 18, 'pl.scroll');
  S('pl.thumb.p', 'pledit', 61, 53, 8, 18, 'pl.scroll');
  S('pl.close.p', 'pledit', 52, 42, 9, 9, 'pl.close');
  S('pl.shade.p', 'pledit', 62, 42, 9, 9, 'pl.shade');
  S('pls.left', 'pledit', 72, 42, 25, 14, 'plShade.left');
  S('pls.fill', 'pledit', 72, 57, 25, 14, 'plShade.fill');
  S('pls.right.active', 'pledit', 99, 42, 50, 14, 'plShade.right');
  S('pls.right.inactive', 'pledit', 99, 57, 50, 14, 'plShade.right');
  // popup menus: items 22x18, hover version at x+23, bar 3 px wide
  var menus = {
    add: { x: 0, items: ['url', 'dir', 'file'], bar: 48 },
    rem: { x: 54, items: ['all', 'crop', 'sel', 'misc'], bar: 100 },
    sel: { x: 104, items: ['inv', 'zero', 'all'], bar: 150 },
    misc: { x: 154, items: ['sort', 'info', 'opts'], bar: 200 },
    list: { x: 204, items: ['new', 'save', 'load'], bar: 250 }
  };
  Object.keys(menus).forEach(function (m) {
    var M = menus[m];
    M.items.forEach(function (it, j) {
      S('plm.' + m + '.' + it, 'pledit', M.x, 111 + j * 19, 22, 18, 'pl.menu.' + m);
      S('plm.' + m + '.' + it + '.h', 'pledit', M.x + 23, 111 + j * 19, 22, 18, 'pl.menu.' + m);
    });
    S('plm.' + m + '.bar', 'pledit', M.bar, 111, 3, M.items.length * 18, 'pl.menu.' + m, U);
  });

  // text.bmp glyph map: char -> [col, row]
  var glyphs = {};
  'ABCDEFGHIJKLMNOPQRSTUVWXYZ"@'.split('').forEach(function (c, i) { glyphs[c] = [i, 0]; });
  glyphs[' '] = [30, 0];
  '0123456789….:()-\'!_+\\/[]^&%,=$#'.split('').forEach(function (c, i) { glyphs[c] = [i, 1]; });
  'ÅÖÄ?*'.split('').forEach(function (c, i) { glyphs[c] = [i, 2]; });
  var subst = { '<': '[', '{': '[', '>': ']', '}': ']', ';': ':', '`': '\'', '~': '-', '|': '/' };
  function glyph(ch) {
    var c = ch.toUpperCase();
    if (c === 'å') c = 'Å'; else if (c === 'ö') c = 'Ö'; else if (c === 'ä') c = 'Ä';
    if (subst[c]) c = subst[c];
    return glyphs[c] || glyphs[' '];
  }

  // Pairs that should differ; lint warns when a pressed or inactive sprite is identical.
  var pairs = [
    ['title.active', 'title.inactive', 'active title bar is identical to inactive'],
    ['shade.active', 'shade.inactive', 'windowshade active bar is identical to inactive'],
    ['eq.title.active', 'eq.title.inactive', 'EQ active title is identical to inactive'],
    ['pl.title.active', 'pl.title.inactive', 'playlist active title is identical to inactive'],
    ['title.options', 'title.options.p'], ['title.min', 'title.min.p'], ['title.close', 'title.close.p'],
    ['title.shade', 'title.shade.p'], ['shade.unshade', 'shade.unshade.p'],
    ['cb.prev', 'cb.prev.p'], ['cb.play', 'cb.play.p'], ['cb.pause', 'cb.pause.p'], ['cb.stop', 'cb.stop.p'],
    ['cb.next', 'cb.next.p'], ['cb.eject', 'cb.eject.p'],
    ['repeat.off', 'repeat.off.p'], ['repeat.on', 'repeat.on.p'], ['shuffle.off', 'shuffle.off.p'], ['shuffle.on', 'shuffle.on.p'],
    ['eqbtn.off', 'eqbtn.off.p'], ['plbtn.off', 'plbtn.off.p'],
    ['pos.thumb', 'pos.thumb.p'], ['vol.thumb', 'vol.thumb.p'], ['bal.thumb', 'bal.thumb.p'],
    ['eq.on.off', 'eq.on.off.p'], ['eq.auto.off', 'eq.auto.off.p'], ['eq.presets', 'eq.presets.p'], ['eq.thumb', 'eq.thumb.p'],
    ['pl.thumb', 'pl.thumb.p']
  ];

  // Inspector groups: which sprites to outline for each bitmap.
  function forBitmap(bmp) {
    return Object.keys(defs).map(function (k) { return defs[k]; }).filter(function (d) { return d.bmp === bmp; });
  }

  SB.sprites = { bitmaps: bitmaps, defs: defs, glyph: glyph, glyphs: glyphs, pairs: pairs, menus: menus, forBitmap: forBitmap };
})(typeof window !== 'undefined' ? window : globalThis);
