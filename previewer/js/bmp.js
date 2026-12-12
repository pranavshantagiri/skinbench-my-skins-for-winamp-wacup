/* BMP decoder -> {width, height, data: RGBA Uint8ClampedArray, ...info}.
   Handles 1/4/8/16/24/32 bpp, RLE4/RLE8, BITFIELDS, top-down and bottom-up,
   the 12-byte OS/2 core header and the 40/52/56/108/124-byte info headers.
   Alpha is always forced opaque: Winamp blits skins with GDI, which ignores it. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  var COMP_NAMES = { 0: 'BI_RGB', 1: 'BI_RLE8', 2: 'BI_RLE4', 3: 'BI_BITFIELDS', 4: 'BI_JPEG', 5: 'BI_PNG', 6: 'BI_ALPHABITFIELDS' };

  function BmpError(msg, code) {
    var e = new Error(msg);
    e.code = code || 'bad';
    return e;
  }

  function maskInfo(mask) {
    if (!mask) return null;
    var shift = 0, bits = 0, m = mask >>> 0;
    while (m && !(m & 1)) { m >>>= 1; shift++; }
    while (m & 1) { m >>>= 1; bits++; }
    return { mask: mask >>> 0, shift: shift, bits: bits, max: bits ? (Math.pow(2, bits) - 1) : 1 };
  }
  function maskVal(v, mi) {
    if (!mi || !mi.bits) return 0;
    var x = (v & mi.mask) >>> mi.shift;
    return mi.bits >= 8 ? (x >>> (mi.bits - 8)) & 255 : Math.round(x * 255 / mi.max);
  }

  function decode(u8) {
    if (!(u8 instanceof Uint8Array)) u8 = new Uint8Array(u8);
    var len = u8.length;
    if (len < 26 || u8[0] !== 0x42 || u8[1] !== 0x4D) throw BmpError('not a BMP (no "BM" signature)', 'notbmp');
    var dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    var u16 = function (o) { return o + 2 <= len ? dv.getUint16(o, true) : 0; };
    var u32 = function (o) { return o + 4 <= len ? dv.getUint32(o, true) : 0; };
    var i32 = function (o) { return o + 4 <= len ? dv.getInt32(o, true) : 0; };

    var offBits = u32(10);
    var hsize = u32(14);
    var w, h, bpp, comp = 0, clrUsed = 0, palEntry = 4;
    var warnings = [];
    if (hsize === 12) {
      w = u16(18); h = dv.getInt16(20, true); bpp = u16(24); palEntry = 3;
    } else if (hsize >= 40 && hsize <= 256) {
      w = i32(18); h = i32(22); bpp = u16(28); comp = u32(30); clrUsed = u32(46);
    } else {
      throw BmpError('unsupported BMP header size ' + hsize, 'header');
    }
    if (comp === 4 || comp === 5) throw BmpError('BMP contains embedded ' + (comp === 4 ? 'JPEG' : 'PNG') + ' data, which Winamp cannot load', 'jpegpng');
    if (comp > 6) throw BmpError('unknown BMP compression ' + comp, 'comp');
    var topDown = h < 0;
    if (topDown) h = -h;
    if (w <= 0 || h <= 0 || w > 16384 || h > 16384) throw BmpError('bad BMP dimensions ' + w + 'x' + h, 'dims');
    if ([1, 4, 8, 16, 24, 32].indexOf(bpp) < 0) throw BmpError('unsupported bit depth ' + bpp, 'bpp');
    if (comp === 1 && bpp !== 8) throw BmpError('RLE8 requires 8 bpp', 'comp');
    if (comp === 2 && bpp !== 4) throw BmpError('RLE4 requires 4 bpp', 'comp');

    // Channel masks. For a 40-byte header with BITFIELDS they follow the header,
    // which is the same file offset (54) as the mask fields of the larger headers.
    var masks = null;
    var extraAfterHeader = 0;
    if (comp === 3 || comp === 6) {
      masks = { r: maskInfo(u32(54)), g: maskInfo(u32(58)), b: maskInfo(u32(62)), a: null };
      if (comp === 6 || hsize >= 56) masks.a = maskInfo(u32(66));
      if (hsize === 40) extraAfterHeader = comp === 6 ? 16 : 12;
    } else if (bpp === 16) {
      masks = { r: maskInfo(0x7C00), g: maskInfo(0x03E0), b: maskInfo(0x001F), a: null };
    } else if (bpp === 32) {
      masks = { r: maskInfo(0xFF0000), g: maskInfo(0xFF00), b: maskInfo(0xFF), a: maskInfo(0xFF000000) };
    }

    // Palette
    var palStart = 14 + hsize + extraAfterHeader;
    var palette = null;
    if (bpp <= 8) {
      var n = clrUsed || (1 << bpp);
      if (n > 256) n = 256;
      var room = Math.floor(((offBits > palStart ? offBits : len) - palStart) / palEntry);
      if (room < n) { if (room > 0) n = room; warnings.push('palette shorter than expected'); }
      palette = new Uint8Array(256 * 3);
      for (var c = 0; c < n; c++) {
        var po = palStart + c * palEntry;
        if (po + 2 >= len) break;
        palette[c * 3] = u8[po + 2]; palette[c * 3 + 1] = u8[po + 1]; palette[c * 3 + 2] = u8[po];
      }
    }
    if (!offBits || offBits >= len) {
      offBits = palStart + (palette ? (clrUsed || (1 << bpp)) * palEntry : 0);
      warnings.push('bad pixel data offset, guessed ' + offBits);
    }

    var out = new Uint8ClampedArray(w * h * 4);
    for (var k = 3; k < out.length; k += 4) out[k] = 255;
    var alpha = null;
    var truncated = false;

    function putIndex(x, row, idx) {
      var o = (row * w + x) * 4, p = idx * 3;
      out[o] = palette[p]; out[o + 1] = palette[p + 1]; out[o + 2] = palette[p + 2];
    }

    if (comp === 1 || comp === 2) {
      decodeRLE(u8, offBits, w, h, comp === 2, putIndex, topDown, warnings);
    } else {
      var stride = Math.floor((bpp * w + 31) / 32) * 4;
      if (offBits + stride * h > len) { truncated = true; warnings.push('pixel data truncated'); }
      if (bpp === 32) alpha = { zero: 0, full: 0, partial: 0 };
      for (var y = 0; y < h; y++) {
        var row = topDown ? y : h - 1 - y;
        var ro = offBits + y * stride;
        if (ro >= len) break;
        for (var x = 0; x < w; x++) {
          var o = (row * w + x) * 4;
          if (bpp <= 8) {
            var bit = x * bpp, byte = u8[ro + (bit >> 3)] || 0;
            var idx = bpp === 8 ? byte : (byte >> (8 - bpp - (bit & 7))) & ((1 << bpp) - 1);
            var p = idx * 3;
            out[o] = palette[p]; out[o + 1] = palette[p + 1]; out[o + 2] = palette[p + 2];
          } else if (bpp === 24) {
            var q = ro + x * 3;
            if (q + 2 < len) { out[o] = u8[q + 2]; out[o + 1] = u8[q + 1]; out[o + 2] = u8[q]; }
          } else if (bpp === 16) {
            var v16 = u16(ro + x * 2);
            out[o] = maskVal(v16, masks.r); out[o + 1] = maskVal(v16, masks.g); out[o + 2] = maskVal(v16, masks.b);
          } else {
            var v = u32(ro + x * 4);
            out[o] = maskVal(v, masks.r); out[o + 1] = maskVal(v, masks.g); out[o + 2] = maskVal(v, masks.b);
            if (masks.a && masks.a.bits) {
              var a = maskVal(v, masks.a);
              if (a === 0) alpha.zero++; else if (a === 255) alpha.full++; else alpha.partial++;
            }
          }
        }
      }
    }

    return {
      width: w, height: h, data: out, bpp: bpp, compression: comp,
      compressionName: COMP_NAMES[comp] || String(comp),
      topDown: topDown, headerSize: hsize, alpha: alpha, truncated: truncated, warnings: warnings
    };
  }

  // RLE is always bottom-up. Pixels skipped by delta / early EOL stay at palette index 0.
  function decodeRLE(u8, off, w, h, four, put, topDown, warnings) {
    var len = u8.length, x = 0, y = 0, p = off;
    for (var yy = 0; yy < h; yy++) for (var xx = 0; xx < w; xx++) put(xx, yy, 0);
    var rowOf = function (yb) { return topDown ? yb : h - 1 - yb; };
    var set = function (idx) {
      if (x < w && y < h) put(x, rowOf(y), idx);
      x++;
    };
    while (p + 1 < len && y < h) {
      var n = u8[p++], c = u8[p++];
      if (n > 0) {
        for (var i = 0; i < n; i++) set(four ? (i & 1 ? c & 15 : c >> 4) : c);
      } else if (c === 0) {
        x = 0; y++;
      } else if (c === 1) {
        return;
      } else if (c === 2) {
        x += u8[p++] || 0; y += u8[p++] || 0;
      } else {
        var bytes = four ? (c + 1) >> 1 : c;
        for (var j = 0; j < c; j++) {
          var b = u8[p + (four ? j >> 1 : j)] || 0;
          set(four ? (j & 1 ? b & 15 : b >> 4) : b);
        }
        p += bytes + (bytes & 1);
      }
    }
    if (p + 1 >= len) warnings.push('RLE data ended without end-of-bitmap marker');
  }

  SB.bmp = { decode: decode, COMP_NAMES: COMP_NAMES };
})(typeof window !== 'undefined' ? window : globalThis);
