/* Lint rules from SKIN-FORMAT.md section 8. Returns [{level, area, msg, file?, sprite?}]. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var U = SB.util;

  function run(model) {
    var out = [];
    function add(level, area, msg, extra) {
      var it = { level: level, area: area, msg: msg };
      if (extra) for (var k in extra) it[k] = extra[k];
      out.push(it);
    }
    var BM = SB.sprites.bitmaps, defs = SB.sprites.defs;
    var known = {};
    Object.keys(BM).forEach(function (k) { known[BM[k].file] = 1; });
    SB.skin.TEXT_FILES.concat(SB.skin.OPTIONAL_BMPS).forEach(function (n) { known[n] = 1; });
    SB.skin.CURSORS.forEach(function (c) { known[c + '.cur'] = 1; known[c + '.ani'] = 1; });

    // --- archive
    (model.archive.warnings || []).forEach(function (w) { add('warning', 'archive', w); });
    var skinFiles = model.files.filter(function (f) { return known[f.lower]; });
    var nestedDirs = {};
    skinFiles.forEach(function (f) { if (f.depth > 0 && model.byName[f.lower] === f) nestedDirs[f.path.slice(0, f.path.lastIndexOf('/'))] = 1; });
    if (model.source === 'archive' && Object.keys(nestedDirs).length) {
      add('warning', 'archive', 'skin files are inside a folder (' + Object.keys(nestedDirs).join(', ') +
        '/); Winamp finds them, but some players expect them at the root');
    }
    Object.keys(model.dupes).forEach(function (n) {
      add('warning', 'archive', 'duplicate file name ' + n + ': ' + model.dupes[n].join(', ') + ' (using ' + model.byName[n].path + ')');
    });
    model.files.forEach(function (f) {
      if (SB.skin.EXEC_EXT.indexOf(U.ext(f.path)) >= 0) add('warning', 'archive', 'executable file inside skin: ' + f.path + ' (never run it)', { file: f.path });
    });
    var oddCase = skinFiles.filter(function (f) { return f.base !== f.lower; }).map(function (f) { return f.base; });
    if (oddCase.length) add('info', 'archive', 'file names not lowercase: ' + oddCase.join(', ') + ' (fine on Windows, matters on case-sensitive hosts)');
    var extras = model.files.filter(function (f) { return !known[f.lower]; }).map(function (f) { return f.path; });
    if (extras.length) add('info', 'archive', extras.length + ' extra file(s) not used by the classic skin: ' + extras.join(', '));

    // --- missing files
    Object.keys(BM).forEach(function (k) {
      var spec = BM[k], e = model.bmp[k];
      if (e.present) return;
      if (spec.missing === 'digits') return;
      var lvl = spec.missing;
      var msg = spec.file + ' is missing';
      if (spec.fallback && e.fallbackFrom) msg += '; using ' + BM[spec.fallback].file + ' instead';
      else msg += '; placeholder drawn';
      add(lvl, 'missing', msg, { file: spec.file });
    });
    if (!model.bmp.numbers.present && !model.bmp.nums_ex.present) add('warning', 'missing', 'no numbers.bmp or nums_ex.bmp; time digits use placeholders', { file: 'numbers.bmp' });
    if (model.bmp.numbers.present && model.bmp.nums_ex.present) add('info', 'missing', 'both numbers.bmp and nums_ex.bmp present; nums_ex.bmp wins');
    SB.skin.TEXT_FILES.forEach(function (n) { if (!model.byName[n]) add('info', 'missing', n + ' not present; defaults used', { file: n }); });
    var curCount = Object.keys(model.cursors).length;
    if (!curCount) add('info', 'missing', 'no cursors (*.cur); system cursors used');
    else if (curCount < SB.skin.CURSORS.length) {
      var missingCur = SB.skin.CURSORS.filter(function (c) { return !model.cursors[c]; });
      add('info', 'missing', curCount + ' of ' + SB.skin.CURSORS.length + ' cursors present; missing: ' + missingCur.join(', '));
    }

    // --- bitmaps
    Object.keys(BM).forEach(function (k) {
      var spec = BM[k], e = model.bmp[k];
      if (!e.present) return;
      if (e.error) {
        add('error', 'bitmap', spec.file + ': ' + e.error, { file: spec.file });
        return;
      }
      var info = e.info;
      var desc = info.width + 'x' + info.height + ', ' + info.bpp + ' bpp' + (info.compression ? ' ' + info.compressionName : '');
      (info.warnings || []).forEach(function (w) { add('warning', 'bitmap', spec.file + ': ' + w, { file: spec.file }); });
      if (info.bpp === 32 && info.alpha) {
        var a = info.alpha;
        if (a.partial || (a.zero && a.full)) add('warning', 'bitmap', spec.file + ': 32 bpp with a real alpha channel; Winamp ignores alpha, so it renders fully opaque here', { file: spec.file });
        else if (a.zero && !a.full) add('info', 'bitmap', spec.file + ': 32 bpp with alpha 0 everywhere; forced opaque like GDI does', { file: spec.file });
      }
      if (info.width > spec.w || info.height > spec.h) add('info', 'bitmap', spec.file + ' is ' + desc + ', larger than the usual ' + spec.w + 'x' + spec.h + '; extra area ignored', { file: spec.file });
      // sprites outside the bitmap, grouped per bitmap
      var outside = SB.sprites.forBitmap(k).filter(function (d) {
        return d.x + d.w > info.width || d.y + d.h > info.height;
      });
      if (outside.length) {
        var names = outside.map(function (d) { return d.id; });
        var shown = names.length > 12 ? names.slice(0, 12).join(', ') + ' and ' + (names.length - 12) + ' more' : names.join(', ');
        add('warning', 'bitmap', spec.file + ' is ' + info.width + 'x' + info.height + ' (expected ' + spec.w + 'x' + spec.h + '); ' +
          outside.length + ' sprite(s) fall partly or fully outside and show the background: ' + shown, { file: spec.file, sprites: names });
      }
    });

    // --- text files
    model.pledit.issues.forEach(function (i) { add(i.level, 'text', i.msg, { file: 'pledit.txt' }); });
    model.viscolor.issues.forEach(function (i) { add(i.level, 'text', i.msg, { file: 'viscolor.txt' }); });
    model.region.issues.forEach(function (i) { add(i.level, 'text', i.msg, { file: 'region.txt' }); });
    if (model.region.present && !Object.keys(model.region.sections).length && !model.region.issues.length) {
      add('info', 'text', 'region.txt has no usable sections', { file: 'region.txt' });
    }

    // --- visual sameness
    SB.sprites.pairs.forEach(function (p) {
      var a = defs[p[0]], b = defs[p[1]];
      var e = model.bmp[a.bmp];
      if (!e.present || e.error || e.placeholder) return;
      if (!inside(a, e.img) || !inside(b, e.img)) return;
      if (samePixels(e.img, a, b)) {
        add('warning', 'visual', p[2] || ('pressed sprite ' + p[1] + ' is identical to ' + p[0] + ' (no visible feedback)'), { file: BM[a.bmp].file, sprites: [p[0], p[1]] });
      }
    });

    var order = { error: 0, warning: 1, info: 2 };
    out.sort(function (x, y) { return order[x.level] - order[y.level]; });
    return out;
  }

  function inside(d, img) { return d.x + d.w <= img.width && d.y + d.h <= img.height; }
  function samePixels(img, a, b) {
    var W = img.width, D = img.data;
    for (var y = 0; y < a.h; y++) for (var x = 0; x < a.w; x++) {
      var p = ((a.y + y) * W + a.x + x) * 4, q = ((b.y + y) * W + b.x + x) * 4;
      if (D[p] !== D[q] || D[p + 1] !== D[q + 1] || D[p + 2] !== D[q + 2]) return false;
    }
    return true;
  }

  SB.lint = { run: run };
})(typeof window !== 'undefined' ? window : globalThis);
