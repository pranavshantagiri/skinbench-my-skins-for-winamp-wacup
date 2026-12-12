/* Turns a SkinModel's RGBA bitmaps into canvases and provides blitting helpers.
   Sprites are clipped to their bitmap: anything outside it is not drawn, so the
   window background shows through (thumbless sliders rely on this). */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  function canvasFrom(img) {
    var c = document.createElement('canvas');
    c.width = img.width; c.height = img.height;
    var ctx = c.getContext('2d');
    var id = ctx.createImageData(img.width, img.height);
    id.data.set(img.data);
    ctx.putImageData(id, 0, 0);
    return c;
  }

  function Gfx(model) {
    this.model = model;
    this.c = {};
    var self = this;
    Object.keys(model.bmp).forEach(function (k) { self.c[k] = canvasFrom(model.bmp[k].img); });
    this.vis = model.viscolor.colors.map(function (c) { return 'rgb(' + c.join(',') + ')'; });
    this.visRGB = model.viscolor.colors;
    this.drawn = { main: [], eq: [], pl: [] };
    this.win = 'main';
    this.graphStrip = this.readStrip();
    this.masks = {};
  }

  Gfx.prototype.begin = function (win) { this.win = win; this.drawn[win] = []; };

  // Raw blit of src rect (clipped to the bitmap) at dx,dy without scaling.
  Gfx.prototype.blit = function (ctx, bmp, sx, sy, sw, sh, dx, dy) {
    var c = this.c[bmp];
    if (!c) return;
    var x0 = Math.max(sx, 0), y0 = Math.max(sy, 0);
    var x1 = Math.min(sx + sw, c.width), y1 = Math.min(sy + sh, c.height);
    if (x1 <= x0 || y1 <= y0) return;
    ctx.drawImage(c, x0, y0, x1 - x0, y1 - y0, dx + (x0 - sx), dy + (y0 - sy), x1 - x0, y1 - y0);
  };

  // Draw sprite by id. cw/ch crop the sprite (e.g. volume frames drawn 13 high).
  Gfx.prototype.spr = function (ctx, id, dx, dy, cw, ch) {
    var d = SB.sprites.defs[id];
    if (!d) return;
    var w = cw == null ? d.w : Math.min(cw, d.w), h = ch == null ? (d.drawH || d.h) : Math.min(ch, d.h);
    this.blit(ctx, d.bmp, d.x, d.y, w, h, dx, dy);
    this.drawn[this.win].push({ id: id, x: dx, y: dy, w: w, h: h });
  };

  // Tile a sprite to fill a rect.
  Gfx.prototype.tile = function (ctx, id, x, y, w, h) {
    var d = SB.sprites.defs[id];
    if (!d || w <= 0 || h <= 0) return;
    ctx.save();
    ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    for (var ty = y; ty < y + h; ty += d.h) for (var tx = x; tx < x + w; tx += d.w) this.blit(ctx, d.bmp, d.x, d.y, d.w, d.h, tx, ty);
    ctx.restore();
    this.drawn[this.win].push({ id: id, x: x, y: y, w: w, h: h });
  };

  // text.bmp string at x,y. maxW clips (in px). With wrap, the string repeats
  // and offset scrolls it left by that many pixels (the marquee).
  Gfx.prototype.text = function (ctx, str, x, y, maxW, offset, wrap) {
    offset = offset || 0;
    var cw = 5;
    if (maxW != null) { ctx.save(); ctx.beginPath(); ctx.rect(x, y, maxW, 6); ctx.clip(); }
    var first = Math.floor(offset / cw), px = x - (offset - first * cw);
    var n = maxW != null ? Math.ceil(maxW / cw) + 1 : str.length;
    for (var i = 0; i < n; i++) {
      var k = first + i, ch;
      if (wrap && str.length) ch = str.charAt(k % str.length);
      else ch = k < str.length ? str.charAt(k) : ' ';
      var g = SB.sprites.glyph(ch);
      this.blit(ctx, 'text', g[0] * cw, g[1] * 6, cw, 6, px + i * cw, y);
    }
    if (maxW != null) ctx.restore();
  };

  // Colour strip for the EQ graph: rgb strings per row.
  Gfx.prototype.readStrip = function () {
    var d = SB.sprites.defs['eq.graph.strip'], img = this.model.bmp.eqmain.img, out = [];
    for (var y = 0; y < d.h; y++) {
      var yy = d.y + y;
      if (d.x < img.width && yy < img.height) {
        var o = (yy * img.width + d.x) * 4;
        out.push('rgb(' + img.data[o] + ',' + img.data[o + 1] + ',' + img.data[o + 2] + ')');
      } else out.push(null);
    }
    return out;
  };

  // Region mask (cached) as {bits, canvas} for a window/shade combination.
  Gfx.prototype.mask = function (win, shade, w, h, rule) {
    var sec = SB.region.sectionFor(win, shade);
    var R = sec && this.model.region.sections[sec];
    if (!R) return null;
    var key = sec + '|' + w + 'x' + h + '|' + rule;
    if (this.masks[key]) return this.masks[key];
    var bits = SB.region.mask(R.polys, w, h, rule);
    var c = document.createElement('canvas');
    c.width = w; c.height = h;
    var ctx = c.getContext('2d'), id = ctx.createImageData(w, h);
    for (var i = 0; i < bits.length; i++) if (bits[i]) { id.data[i * 4 + 3] = 255; }
    ctx.putImageData(id, 0, 0);
    return (this.masks[key] = { bits: bits, canvas: c, polys: R.polys, w: w, h: h });
  };

  SB.Gfx = Gfx;
  SB.gfx = { canvasFrom: canvasFrom };
})(typeof window !== 'undefined' ? window : globalThis);
