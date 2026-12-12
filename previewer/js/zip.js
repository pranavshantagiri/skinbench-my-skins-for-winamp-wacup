/* Minimal zip reader: finds the end-of-central-directory record, walks the
   central directory and inflates stored (0) or deflated (8) entries using the
   browser's DecompressionStream('deflate-raw'). No zip64, no encryption. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  var CP437_HIGH = 'ÇüéâäàåçêëèïîìÄÅÉæÆôöòûùÿÖÜ¢£¥₧ƒáíóúñÑªº¿⌐¬½¼¡«»░▒▓│┤╡╢╖╕╣║╗╝╜╛┐└┴┬├─┼╞╟╚╔╩╦╠═╬╧╨╤╥╙╘╒╓╫╪┘┌█▄▌▐▀αßΓπΣσµτΦΘΩδ∞φε∩≡±≥≤⌠⌡÷≈°∙·√ⁿ²■ ';

  function decodeName(bytes, utf8) {
    if (utf8 && typeof TextDecoder !== 'undefined') {
      try { return new TextDecoder('utf-8', { fatal: true }).decode(bytes); } catch (e) { /* fall through */ }
    }
    var s = '';
    for (var i = 0; i < bytes.length; i++) {
      var c = bytes[i];
      s += c < 128 ? String.fromCharCode(c) : CP437_HIGH.charAt(c - 128);
    }
    return s;
  }

  function isZip(u8) {
    return !!u8 && u8.length >= 4 && u8[0] === 0x50 && u8[1] === 0x4B &&
      (u8[2] === 3 || u8[2] === 5 || u8[2] === 7) ;
  }

  function findEOCD(dv, len) {
    var min = Math.max(0, len - 22 - 0xFFFF);
    for (var i = len - 22; i >= min; i--) {
      if (dv.getUint32(i, true) === 0x06054B50) return i;
    }
    return -1;
  }

  // Streams in flight are kept referenced here; otherwise Chrome can collect a
  // pipe that nothing else points at and its promise never settles.
  var live = [];

  function inflateRaw(u8) {
    if (typeof DecompressionStream === 'undefined') {
      return Promise.reject(new Error('this browser has no DecompressionStream; cannot inflate zip entries'));
    }
    var ds = new DecompressionStream('deflate-raw');
    var job = { ds: ds, input: u8 };
    live.push(job);
    var writer = ds.writable.getWriter();
    writer.write(u8).catch(function () { /* surfaced by the reader */ });
    writer.close().catch(function () { /* same */ });
    var reader = ds.readable.getReader(), chunks = [], total = 0;
    job.reader = reader;
    function pump() {
      return reader.read().then(function (r) {
        if (r.done) return;
        chunks.push(r.value); total += r.value.length;
        return pump();
      });
    }
    var done = function () { var i = live.indexOf(job); if (i >= 0) live.splice(i, 1); };
    return pump().then(function () {
      done();
      var out = new Uint8Array(total), o = 0;
      chunks.forEach(function (c) { out.set(c, o); o += c.length; });
      return out;
    }, function (e) { done(); throw e; });
  }

  function skipName(path) {
    if (/(^|\/)__MACOSX\//i.test(path)) return true;
    var base = path.slice(path.lastIndexOf('/') + 1);
    if (base === '.DS_Store' || base.indexOf('._') === 0 || base === 'Thumbs.db') return true;
    return false;
  }

  /* Returns Promise<{entries:[{path, data, size, method, lastModified}], warnings:[]}> */
  function read(u8) {
    if (!(u8 instanceof Uint8Array)) u8 = new Uint8Array(u8);
    var warnings = [];
    var dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    var len = u8.length;
    if (len < 22) return Promise.reject(new Error('not a zip (file too small)'));
    var eocd = findEOCD(dv, len);
    if (eocd < 0) return Promise.reject(new Error('not a zip (no end-of-central-directory record)'));
    var total = dv.getUint16(eocd + 10, true);
    var cdSize = dv.getUint32(eocd + 12, true);
    var cdOff = dv.getUint32(eocd + 16, true);
    // Self-extractors and prepended junk shift every offset; the EOCD position tells us by how much.
    var shift = 0;
    if (cdOff + cdSize !== eocd && eocd - cdSize >= 0) {
      shift = eocd - cdSize - cdOff;
      cdOff = eocd - cdSize;
      warnings.push('central directory offset adjusted by ' + shift + ' bytes');
    }
    var p = cdOff, jobs = [];
    for (var n = 0; n < total; n++) {
      if (p + 46 > len || dv.getUint32(p, true) !== 0x02014B50) {
        warnings.push('central directory truncated after ' + n + ' of ' + total + ' entries');
        break;
      }
      var flags = dv.getUint16(p + 8, true);
      var method = dv.getUint16(p + 10, true);
      var mtime = dv.getUint16(p + 12, true), mdate = dv.getUint16(p + 14, true);
      var csize = dv.getUint32(p + 20, true);
      var usize = dv.getUint32(p + 24, true);
      var nlen = dv.getUint16(p + 28, true), elen = dv.getUint16(p + 30, true), clen = dv.getUint16(p + 32, true);
      var loff = dv.getUint32(p + 42, true) + shift;
      var path = decodeName(u8.subarray(p + 46, p + 46 + nlen), (flags & 0x800) !== 0).replace(/\\/g, '/');
      p += 46 + nlen + elen + clen;

      if (path.charAt(path.length - 1) === '/' || skipName(path)) continue;
      if (flags & 1) { warnings.push(path + ': encrypted entry skipped'); continue; }
      if (loff + 30 > len || dv.getUint32(loff, true) !== 0x04034B50) {
        warnings.push(path + ': bad local header');
        continue;
      }
      var start = loff + 30 + dv.getUint16(loff + 26, true) + dv.getUint16(loff + 28, true);
      var raw = u8.subarray(start, Math.min(len, start + csize));
      var lastModified = new Date(1980 + (mdate >> 9), ((mdate >> 5) & 15) - 1, mdate & 31,
        mtime >> 11, (mtime >> 5) & 63, (mtime & 31) * 2).getTime();
      jobs.push([path, method, raw, usize, lastModified]);
    }
    var entries = [];
    return jobs.reduce(function (p, j) {
      return p.then(function () {
        return entryJob(j[0], j[1], j[2], j[3], j[4], warnings).then(function (e) { if (e) entries.push(e); });
      });
    }, Promise.resolve()).then(function () {
      return { entries: entries, warnings: warnings };
    });
  }

  function entryJob(path, method, raw, usize, lastModified, warnings) {
    var done = function (data) {
      return { path: path, data: data, size: data.length, method: method, lastModified: lastModified };
    };
    if (method === 0) return Promise.resolve(done(raw.slice()));
    if (method === 8) {
      return inflateRaw(raw).then(done, function (e) {
        warnings.push(path + ': inflate failed (' + (e && e.message || e) + ')');
        return null;
      });
    }
    warnings.push(path + ': unsupported compression method ' + method);
    return Promise.resolve(null);
  }

  SB.zip = { live: live, read: read, isZip: isZip, inflateRaw: inflateRaw, decodeName: decodeName };
})(typeof window !== 'undefined' ? window : globalThis);
