#!/usr/bin/env node
/* Loads the data-side modules (zip, bmp, textcfg, sprites, layout, skin, lint)
   into a vm context and runs them against every samples/*.wsz.
   Usage: node previewer/tools/test-node.js [skin.wsz ...]
   Exits non-zero if any module throws. */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.resolve(__dirname, '..');
const FILES = ['js/core.js', 'js/zip.js', 'js/bmp.js', 'js/textcfg.js', 'js/sprites.js', 'js/layout.js', 'js/skin.js', 'js/lint.js', 'js/render/region.js'];

const ctx = vm.createContext({
  console, TextDecoder, DecompressionStream, Blob, Response, Uint8Array, Uint8ClampedArray, DataView, ArrayBuffer, Promise, Date, Math
});
for (const f of FILES) vm.runInContext(fs.readFileSync(path.join(ROOT, f), 'utf8'), ctx, { filename: f });
const SB = ctx.SB;

function selfTests() {
  const fails = [];
  const t = (name, cond) => { if (!cond) fails.push(name); };
  // BMP: 2x2 4bpp RLE4 and 1bpp and 16bpp synthetic images
  function bmp(hsize, w, h, bpp, comp, pal, pixels) {
    const palBytes = pal.length * 4;
    const off = 14 + hsize + palBytes;
    const b = Buffer.alloc(off + pixels.length);
    b.write('BM', 0); b.writeUInt32LE(b.length, 2); b.writeUInt32LE(off, 10);
    b.writeUInt32LE(hsize, 14); b.writeInt32LE(w, 18); b.writeInt32LE(h, 22); b.writeUInt16LE(1, 26);
    b.writeUInt16LE(bpp, 28); b.writeUInt32LE(comp, 30); b.writeUInt32LE(pal.length, 46);
    pal.forEach((c, i) => { b[14 + hsize + i * 4] = c[2]; b[15 + hsize + i * 4] = c[1]; b[16 + hsize + i * 4] = c[0]; });
    Buffer.from(pixels).copy(b, off);
    return new Uint8Array(b);
  }
  const pal = [[0, 0, 0], [255, 0, 0], [0, 255, 0]];
  let img = SB.bmp.decode(bmp(40, 2, 2, 1, 0, pal.slice(0, 2), [0x80, 0, 0, 0, 0x40, 0, 0, 0]));
  // bottom row (y=1) first: pixel0 = 1 -> red at (0,1); top row pixel1 = 1 -> red at (1,0)
  t('1bpp bottom-up', img.data[(1 * 2 + 0) * 4] === 255 && img.data[(0 * 2 + 1) * 4] === 255 && img.data[0] === 0);
  img = SB.bmp.decode(bmp(40, 4, 2, 8, 1, pal, [4, 1, 0, 0, 0, 3, 2, 0, 1, 0, 0, 1]));
  t('rle8 run', img.data[(1 * 4 + 3) * 4] === 255 && img.data[(1 * 4 + 0) * 4] === 255);
  t('rle8 absolute', img.data[(0 * 4 + 0) * 4 + 1] === 255 && img.data[(0 * 4 + 1) * 4] === 0 && img.data[(0 * 4 + 2) * 4 + 1] === 0);
  img = SB.bmp.decode(bmp(40, 4, 1, 4, 2, pal, [4, 0x12, 0, 1]));
  t('rle4', img.data[0] === 255 && img.data[4 + 1] === 255 && img.data[8] === 255);
  const p16 = bmp(40, 1, 1, 16, 0, [], [0x00, 0x7C, 0, 0]);
  img = SB.bmp.decode(p16);
  t('16bpp 555', img.data[0] === 255 && img.data[1] === 0);
  const p32 = bmp(40, 1, 1, 32, 0, [], [10, 20, 30, 0]);
  img = SB.bmp.decode(p32);
  t('32bpp forced opaque', img.data[3] === 255 && img.data[0] === 30 && img.alpha.zero === 1);
  // core header 24bpp top-down? core header can't be top-down; plain core 24bpp
  const core = Buffer.alloc(14 + 12 + 4); core.write('BM'); core.writeUInt32LE(26, 10); core.writeUInt32LE(12, 14);
  core.writeUInt16LE(1, 18); core.writeInt16LE(1, 20); core.writeUInt16LE(1, 22); core.writeUInt16LE(24, 24);
  core[26] = 1; core[27] = 2; core[28] = 3;
  img = SB.bmp.decode(new Uint8Array(core));
  t('core header 24bpp', img.data[0] === 3 && img.data[2] === 1);
  // text configs
  const r = SB.textcfg.parseRegion('[Normal]\nNumPoints=3, 3\nPointList=0,0, 10,0, , 10,10, 0,0, 5,0, 5,5\n[Bogus]\nx=1');
  t('region empty token', r.sections.normal && r.sections.normal.polys.length === 2);
  t('region unknown section', r.issues.some(i => /unknown section/.test(i.msg)));
  const bad = SB.textcfg.parseRegion('[Normal]\nNumPoints=4\nPointList=0,0,1,1');
  t('region count mismatch', !bad.sections.normal && bad.issues[0].level === 'error');
  const v = SB.textcfg.parseViscolor('1,2,3, // c\n300,-5,7\n');
  t('viscolor clamp', v.count === 2 && v.colors[1][0] === 255 && v.colors[1][1] === 0 && v.issues.length === 1);
  const pl = SB.textcfg.parsePledit('[text]\nnormal=#ABCDEF\nCurrent=zz\n');
  t('pledit case-insensitive', pl.colors.normal === '#ABCDEF' && pl.colors.current === '#FFFFFF' && pl.issues.some(i => /bad colour/.test(i.msg)));
  t('glyph map', SB.sprites.glyph('a')[0] === 0 && SB.sprites.glyph('#')[0] === 30 && SB.sprites.glyph('{')[0] === 22 && SB.sprites.glyph('é')[0] === 30);
  // region mask: square 0..2 covers exactly 4 px
  const m = SB.region.mask([[[0, 0], [2, 0], [2, 2], [0, 2]]], 4, 4, 'evenodd');
  t('region mask square', m.reduce((a, b) => a + b, 0) === 4 && m[0] && m[5] && !m[2]);
  return fails;
}

async function testSkin(file) {
  const u8 = new Uint8Array(fs.readFileSync(file));
  const z = await SB.zip.read(u8);
  const model = SB.skin.build(z.entries, { name: path.basename(file), archive: { warnings: z.warnings } });
  const lint = SB.lint.run(model);
  const bm = Object.keys(model.bmp).map(k => {
    const e = model.bmp[k];
    if (e.placeholder) return k + ':MISSING';
    if (e.fallbackFrom) return k + ':<' + e.fallbackFrom;
    return k + ':' + e.info.width + 'x' + e.info.height + '/' + e.info.bpp + (e.info.compression ? e.info.compressionName.replace('BI_', '/') : '');
  });
  const regions = Object.keys(model.region.sections).map(k => k + '(' + model.region.sections[k].polys.length + ')');
  // render-independent sanity: masks for each region section
  Object.keys(model.region.sections).forEach(k => {
    const s = model.region.sections[k];
    SB.region.mask(s.polys, 275, k.indexOf('ws') >= 0 || k === 'windowshade' ? 14 : 116, 'evenodd');
  });
  return { model, lint, bm, regions, entries: z.entries.length };
}

(async () => {
  let failed = 0;
  const st = selfTests();
  if (st.length) { console.log('SELF-TEST FAILURES: ' + st.join(', ')); failed++; } else console.log('self-tests: ok');

  const args = process.argv.slice(2);
  const sampleDir = path.resolve(ROOT, '..', 'samples');
  const skins = args.length ? args : (fs.existsSync(sampleDir) ? fs.readdirSync(sampleDir).filter(f => /\.(wsz|zip)$/i.test(f)).map(f => path.join(sampleDir, f)) : []);
  if (!skins.length) console.log('no sample skins found in ' + sampleDir);
  for (const s of skins) {
    try {
      const r = await testSkin(s);
      const count = l => r.lint.filter(x => x.level === l).length;
      console.log('\n== ' + path.basename(s) + '  (' + r.entries + ' entries)  E' + count('error') + ' W' + count('warning') + ' I' + count('info'));
      console.log('   bitmaps: ' + r.bm.join(' '));
      console.log('   digits: ' + r.model.digits + '  viscolor: ' + r.model.viscolor.count + '  pledit font: ' + r.model.pledit.font + ' ' + JSON.stringify(r.model.pledit.colors) + '  regions: ' + (r.regions.join(' ') || '-') + '  cursors: ' + Object.keys(r.model.cursors).length);
      for (const l of r.lint) if (l.level !== 'info' || process.env.VERBOSE) console.log('   [' + l.level[0].toUpperCase() + '] ' + l.msg);
    } catch (e) {
      failed++;
      console.log('\n== ' + path.basename(s) + '  EXCEPTION: ' + (e && e.stack || e));
    }
  }
  console.log(failed ? '\nFAILED (' + failed + ')' : '\nall ok');
  process.exit(failed ? 1 : 0);
})();
