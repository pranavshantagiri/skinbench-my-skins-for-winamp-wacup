/* skinbench previewer: global namespace, event bus, small helpers.
   Every other file is an IIFE that registers itself as SB.<key>. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  function Bus() { this.handlers = {}; }
  Bus.prototype.on = function (ev, fn) {
    (this.handlers[ev] = this.handlers[ev] || []).push(fn);
    return fn;
  };
  Bus.prototype.off = function (ev, fn) {
    var l = this.handlers[ev];
    if (l) this.handlers[ev] = l.filter(function (f) { return f !== fn; });
  };
  Bus.prototype.emit = function (ev, a, b) {
    var l = this.handlers[ev];
    if (!l) return;
    l.slice().forEach(function (fn) {
      try { fn(a, b); } catch (e) { (root.console || console).error(e); }
    });
  };

  SB.bus = new Bus();

  SB.util = {
    clamp: function (v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; },
    basename: function (p) { var s = String(p).replace(/\\/g, '/'); return s.slice(s.lastIndexOf('/') + 1); },
    depth: function (p) { return (String(p).replace(/\\/g, '/').match(/\//g) || []).length; },
    ext: function (p) { var b = SB.util.basename(p), i = b.lastIndexOf('.'); return i < 0 ? '' : b.slice(i + 1).toLowerCase(); },
    stem: function (p) { var b = SB.util.basename(p), i = b.lastIndexOf('.'); return (i < 0 ? b : b.slice(0, i)); },
    hex: function (rgb) {
      return '#' + rgb.map(function (v) { return (v < 16 ? '0' : '') + v.toString(16); }).join('');
    },
    // Text files in skins are ANSI (Windows-1252 in practice). Latin-1 is close enough
    // for everything we parse, and a UTF-8 BOM switches to UTF-8.
    decodeText: function (u8) {
      if (!u8) return '';
      if (u8[0] === 0xEF && u8[1] === 0xBB && u8[2] === 0xBF) {
        if (typeof TextDecoder !== 'undefined') return new TextDecoder('utf-8').decode(u8.subarray(3));
        u8 = u8.subarray(3);
      }
      var s = '', CH = 8192;
      for (var i = 0; i < u8.length; i += CH) s += String.fromCharCode.apply(null, u8.subarray(i, i + CH));
      return s;
    },
    fmtTime: function (sec) {
      sec = Math.max(0, Math.floor(sec || 0));
      var m = Math.floor(sec / 60), s = sec % 60;
      return m + ':' + (s < 10 ? '0' : '') + s;
    },
    sameBytes: function (a, b) {
      if (a.length !== b.length) return false;
      for (var i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
      return true;
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
