/* Parsers for the text files in a skin: pledit.txt, viscolor.txt, region.txt.
   All parsers are forgiving and report problems as {level, msg} issues. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  var PLEDIT_DEFAULTS = { normal: '#00FF00', current: '#FFFFFF', normalbg: '#000000', selectedbg: '#0000FF', font: 'Arial' };

  // Default visualizer palette (classic colours used when viscolor.txt is missing or short).
  var VIS_DEFAULTS = [
    [0, 0, 0], [24, 33, 41], [239, 49, 16], [206, 41, 16], [214, 90, 0], [214, 102, 0],
    [214, 115, 0], [198, 123, 8], [222, 165, 24], [214, 181, 33], [189, 222, 41], [148, 222, 33],
    [41, 206, 16], [50, 190, 16], [57, 181, 16], [49, 156, 8], [41, 148, 0], [24, 132, 8],
    [255, 255, 255], [214, 214, 222], [181, 189, 189], [160, 170, 175], [148, 156, 165], [150, 150, 150]
  ];

  function isComment(t) { return t.charAt(0) === ';' || t.charAt(0) === '#' || t.slice(0, 2) === '//'; }

  /* Generic ini: [{name, lname, line, keys:[{key, lkey, value, line}]}]. Lines without "="
     that follow a key are treated as a continuation of that key's value. */
  function parseIni(text) {
    var sections = [], cur = { name: '', lname: '', line: 0, keys: [] }, lastKey = null;
    sections.push(cur);
    text.split(/\r\n|\r|\n/).forEach(function (raw, i) {
      var t = raw.trim();
      if (!t || isComment(t)) return;
      var m = /^\[([^\]]*)\]/.exec(t);
      if (m) {
        cur = { name: m[1].trim(), lname: m[1].trim().toLowerCase(), line: i + 1, keys: [] };
        sections.push(cur);
        lastKey = null;
        return;
      }
      var eq = t.indexOf('=');
      if (eq > 0) {
        var key = t.slice(0, eq).trim();
        lastKey = { key: key, lkey: key.toLowerCase(), value: t.slice(eq + 1).trim(), line: i + 1 };
        cur.keys.push(lastKey);
      } else if (lastKey && /^[\d\s,\-]+$/.test(t)) {
        lastKey.value += ' ' + t;
      } else {
        cur.stray = (cur.stray || 0) + 1;
      }
    });
    return sections;
  }

  function parseHex(v) {
    var m = /^#?\s*([0-9a-fA-F]{6})\b/.exec(String(v).trim());
    if (!m) return null;
    return '#' + m[1].toUpperCase();
  }

  function parsePledit(text) {
    var res = { colors: {}, font: PLEDIT_DEFAULTS.font, hasText: false, issues: [], present: text != null };
    Object.keys(PLEDIT_DEFAULTS).forEach(function (k) { if (k !== 'font') res.colors[k] = PLEDIT_DEFAULTS[k]; });
    if (text == null) return res;
    var secs = parseIni(text);
    var sec = secs.filter(function (s) { return s.lname === 'text'; })[0];
    if (!sec) {
      res.issues.push({ level: 'warning', msg: 'pledit.txt has no [Text] section; default colours used' });
      return res;
    }
    res.hasText = true;
    sec.keys.forEach(function (k) {
      if (k.lkey === 'font') { if (k.value) res.font = k.value; return; }
      if (k.lkey in PLEDIT_DEFAULTS) {
        var hex = parseHex(k.value);
        if (hex) res.colors[k.lkey] = hex;
        else res.issues.push({ level: 'warning', msg: 'pledit.txt line ' + k.line + ': bad colour "' + k.value + '" for ' + k.key });
      }
    });
    ['normal', 'current', 'normalbg', 'selectedbg'].forEach(function (k) {
      if (!sec.keys.some(function (x) { return x.lkey === k; })) {
        res.issues.push({ level: 'info', msg: 'pledit.txt: ' + k + ' not set, default ' + PLEDIT_DEFAULTS[k] + ' used' });
      }
    });
    return res;
  }

  function parseViscolor(text) {
    var res = { colors: VIS_DEFAULTS.map(function (c) { return c.slice(); }), count: 0, issues: [], present: text != null };
    if (text == null) return res;
    var lines = text.split(/\r\n|\r|\n/);
    for (var i = 0; i < lines.length && res.count < 24; i++) {
      var m = /^\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)/.exec(lines[i]);
      if (!m) continue;
      var c = [m[1], m[2], m[3]].map(function (v) { return Math.max(0, Math.min(255, parseInt(v, 10))); });
      res.colors[res.count++] = c;
    }
    if (res.count < 24) {
      res.issues.push({ level: 'warning', msg: 'viscolor.txt has ' + res.count + ' colours (24 expected); the rest use defaults' });
    }
    return res;
  }

  var REGION_SECTIONS = { normal: 'normal', windowshade: 'windowshade', equalizer: 'equalizer', equalizerws: 'equalizerws' };

  function tokens(v) {
    return String(v || '').split(/[\s,]+/).filter(function (t) { return t !== ''; });
  }

  /* -> {sections: {normal: {polys: [[[x,y],...], ...]}}, issues} */
  function parseRegion(text) {
    var res = { sections: {}, issues: [], present: text != null };
    if (text == null) return res;
    parseIni(text).forEach(function (sec) {
      if (!sec.name && !sec.keys.length) return;
      var key = REGION_SECTIONS[sec.lname];
      if (!key) {
        res.issues.push({ level: 'warning', msg: 'region.txt: unknown section [' + sec.name + '] ignored' });
        return;
      }
      var np = null, pl = null;
      sec.keys.forEach(function (k) {
        if (k.lkey === 'numpoints') np = k;
        else if (k.lkey === 'pointlist') pl = k;
      });
      if (!np || !pl) {
        res.issues.push({ level: 'error', msg: 'region.txt [' + sec.name + ']: missing ' + (!np ? 'NumPoints' : 'PointList') });
        return;
      }
      var counts = tokens(np.value).map(Number), pts = tokens(pl.value).map(Number);
      if (counts.some(isNaN) || pts.some(isNaN)) {
        res.issues.push({ level: 'error', msg: 'region.txt [' + sec.name + ']: non-numeric value; region ignored' });
        return;
      }
      var sum = counts.reduce(function (a, b) { return a + b; }, 0);
      if (sum * 2 !== pts.length) {
        res.issues.push({ level: 'error', msg: 'region.txt [' + sec.name + ']: NumPoints adds up to ' + sum +
          ' points (' + sum * 2 + ' numbers) but PointList has ' + pts.length + ' numbers; region ignored' });
        return;
      }
      var polys = [], o = 0;
      counts.forEach(function (n, i) {
        var poly = [];
        for (var j = 0; j < n; j++, o += 2) poly.push([pts[o], pts[o + 1]]);
        if (n < 3) res.issues.push({ level: 'warning', msg: 'region.txt [' + sec.name + ']: polygon ' + (i + 1) + ' has ' + n + ' points; skipped' });
        else polys.push(poly);
      });
      if (polys.length) res.sections[key] = { name: sec.name, polys: polys, counts: counts };
    });
    return res;
  }

  SB.textcfg = {
    parseIni: parseIni, parsePledit: parsePledit, parseViscolor: parseViscolor, parseRegion: parseRegion,
    PLEDIT_DEFAULTS: PLEDIT_DEFAULTS, VIS_DEFAULTS: VIS_DEFAULTS
  };
})(typeof window !== 'undefined' ? window : globalThis);
