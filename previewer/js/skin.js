/* Builds a SkinModel from a flat list of files ({path, data: Uint8Array}).
   Pure data: no DOM, so it also runs under Node for tools/test-node.js. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var U = SB.util;

  var CURSORS = ['normal', 'titlebar', 'mainmenu', 'min', 'close', 'winbut', 'posbar', 'volbal', 'songname',
    'wsnormal', 'wsclose', 'wsmin', 'wswinbut', 'wsposbar', 'mmenu',
    'eqnormal', 'eqtitle', 'eqclose', 'eqslid',
    'pnormal', 'ptbar', 'pclose', 'pwinbut', 'pvscroll', 'psize', 'pwsnorm', 'pwssize'];
  var TEXT_FILES = ['pledit.txt', 'viscolor.txt', 'region.txt'];
  var OPTIONAL_BMPS = ['gen.bmp', 'genex.bmp', 'video.bmp', 'mb.bmp', 'avs.bmp'];
  var EXEC_EXT = ['exe', 'dll', 'com', 'bat', 'cmd', 'scr', 'pif', 'vbs', 'js', 'jse', 'wsf', 'msi', 'ps1', 'lnk', 'hta', 'jar'];

  // Magenta/black checker, 4 px cells, used for any bitmap we could not load.
  function placeholder(w, h) {
    var data = new Uint8ClampedArray(w * h * 4);
    for (var y = 0; y < h; y++) for (var x = 0; x < w; x++) {
      var o = (y * w + x) * 4, on = ((x >> 2) + (y >> 2)) & 1;
      data[o] = on ? 255 : 0; data[o + 1] = 0; data[o + 2] = on ? 255 : 0; data[o + 3] = 255;
    }
    return { width: w, height: h, data: data };
  }

  function index(files) {
    var byName = {}, dupes = {};
    var list = files.map(function (f, i) {
      var path = String(f.path || f.name).replace(/\\/g, '/').replace(/^\/+/, '');
      return { path: path, base: U.basename(path), lower: U.basename(path).toLowerCase(), depth: U.depth(path),
        data: f.data, size: f.data ? f.data.length : 0, lastModified: f.lastModified || 0, order: i };
    });
    list.forEach(function (f) {
      var cur = byName[f.lower];
      if (cur) {
        (dupes[f.lower] = dupes[f.lower] || [cur.path]).push(f.path);
        if (f.depth < cur.depth) byName[f.lower] = f;
      } else byName[f.lower] = f;
    });
    return { list: list, byName: byName, dupes: dupes };
  }

  /* cache: optional {key -> decoded} reused across rebuilds (watch mode). */
  function build(files, opts) {
    opts = opts || {};
    var cache = opts.cache || null;
    var idx = index(files);
    var model = {
      name: opts.name || 'skin',
      source: opts.source || 'archive',
      files: idx.list, byName: idx.byName, dupes: idx.dupes,
      bmp: {}, issues: [], cursors: {}, archive: opts.archive || {}
    };
    var BM = SB.sprites.bitmaps;
    Object.keys(BM).forEach(function (key) {
      var spec = BM[key], f = idx.byName[spec.file];
      var entry = { key: key, file: spec.file, present: !!f, path: f ? f.path : null, img: null, info: null, error: null, placeholder: false, fallbackFrom: null };
      if (f) {
        var ck = f.path + '|' + f.size + '|' + f.lastModified;
        var dec = cache && cache[ck];
        if (!dec) {
          try { dec = { img: SB.bmp.decode(f.data) }; } catch (e) { dec = { error: e.message, code: e.code }; }
          if (cache) cache[ck] = dec;
        }
        if (dec.img) { entry.img = dec.img; entry.info = dec.img; }
        else { entry.error = dec.error; entry.errorCode = dec.code; }
      }
      model.bmp[key] = entry;
    });
    // balance falls back to volume
    var bal = model.bmp.balance;
    if (!bal.img && model.bmp.volume.img) {
      bal.img = model.bmp.volume.img;
      bal.fallbackFrom = 'volume';
    }
    // nums_ex wins over numbers
    model.digitsEx = !!model.bmp.nums_ex.img;
    model.digits = model.digitsEx ? 'nums_ex' : 'numbers';
    // anything still missing becomes a placeholder
    Object.keys(model.bmp).forEach(function (key) {
      var e = model.bmp[key];
      if (!e.img) {
        e.img = placeholder(BM[key].w, BM[key].h);
        e.placeholder = true;
      }
    });

    function text(name) { var f = idx.byName[name]; return f ? U.decodeText(f.data) : null; }
    model.pledit = SB.textcfg.parsePledit(text('pledit.txt'));
    model.viscolor = SB.textcfg.parseViscolor(text('viscolor.txt'));
    model.region = SB.textcfg.parseRegion(text('region.txt'));

    CURSORS.forEach(function (c) {
      var f = idx.byName[c + '.cur'] || idx.byName[c + '.ani'];
      if (f) model.cursors[c] = f;
    });
    return model;
  }

  SB.skin = {
    build: build, placeholder: placeholder, index: index,
    CURSORS: CURSORS, TEXT_FILES: TEXT_FILES, OPTIONAL_BMPS: OPTIONAL_BMPS, EXEC_EXT: EXEC_EXT
  };
})(typeof window !== 'undefined' ? window : globalThis);
