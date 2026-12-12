/* region.txt support: rasterises polygons to a per-pixel mask by sampling
   pixel centres, which gives the same "integer vertices exclude the right and
   bottom edge" behaviour as a GDI polygon region, with hard edges. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  // -> Uint8Array(w*h), 1 = inside
  function mask(polys, w, h, rule) {
    var m = new Uint8Array(w * h);
    var nonzero = rule === 'nonzero';
    var edges = [];
    polys.forEach(function (poly) {
      for (var i = 0; i < poly.length; i++) {
        var a = poly[i], b = poly[(i + 1) % poly.length];
        if (a[1] !== b[1]) edges.push([a[0], a[1], b[0], b[1]]);
      }
    });
    var xs = [];
    for (var y = 0; y < h; y++) {
      var cy = y + 0.5;
      xs.length = 0;
      for (var e = 0; e < edges.length; e++) {
        var E = edges[e], y0 = E[1], y1 = E[3];
        if ((cy >= y0 && cy < y1) || (cy >= y1 && cy < y0)) {
          xs.push({ x: E[0] + (cy - y0) * (E[2] - E[0]) / (y1 - y0), d: y1 > y0 ? 1 : -1 });
        }
      }
      if (!xs.length) continue;
      xs.sort(function (p, q) { return p.x - q.x; });
      var wind = 0;
      for (var k = 0; k < xs.length - 1; k++) {
        wind += nonzero ? xs[k].d : 1;
        var inside = nonzero ? wind !== 0 : (wind & 1) === 1;
        if (!inside) continue;
        var xa = Math.max(0, Math.ceil(xs[k].x - 0.5)), xb = Math.min(w, Math.ceil(xs[k + 1].x - 0.5));
        for (var x = xa; x < xb; x++) m[y * w + x] = 1;
      }
    }
    return m;
  }

  function sectionFor(win, shade) {
    if (win === 'main') return shade ? 'windowshade' : 'normal';
    if (win === 'eq') return shade ? 'equalizerws' : 'equalizer';
    return null;
  }

  SB.region = { mask: mask, sectionFor: sectionFor };
})(typeof window !== 'undefined' ? window : globalThis);
