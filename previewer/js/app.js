/* Boot, skin loading pipeline, render loop, keyboard shortcuts. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var $ = function (id) { return document.getElementById(id); };
  var S = SB.state;
  var app = { model: null, gfx: null, lint: [], decodeCache: {} };
  var dirty = true, readyPending = false, last = 0;

  function message(msg, isErr) {
    var m = $('status-msg');
    m.textContent = msg || '';
    m.classList.toggle('error', !!isErr);
  }
  function error(e) {
    var msg = e && e.message ? e.message : String(e);
    message(msg, true);
    if (root.console) console.warn('skinbench:', msg);
  }

  function loadArchive(name, u8, opts) {
    opts = opts || {};
    if (!SB.zip.isZip(u8)) {
      var why = u8 && u8[0] === 0x42 && u8[1] === 0x4D ? 'a single BMP is not a skin; drop the whole folder or a .wsz' : 'not a zip archive';
      SB.lintPanel.render([], name + ': ' + why);
      error(name + ': ' + why);
      return Promise.resolve(null);
    }
    return SB.zip.read(u8).then(function (z) {
      return loadFiles(z.entries, { name: name.replace(/^.*[\\/]/, ''), source: 'archive', archive: { warnings: z.warnings }, keepState: opts.keepState });
    }).catch(function (e) {
      SB.lintPanel.render([], name + ': ' + e.message);
      error(name + ': ' + e.message);
      return null;
    });
  }

  function loadFiles(files, opts) {
    opts = opts || {};
    // keep the decode cache only across reloads of the same source (watch mode)
    if (!opts.keepState) app.decodeCache = {};
    var model = SB.skin.build(files, { name: opts.name, source: opts.source || 'archive', archive: opts.archive || {}, cache: app.decodeCache });
    var lint = SB.lint.run(model);
    var gfx = new SB.Gfx(model);
    app.model = model; app.gfx = gfx; app.lint = lint;
    SB.stage.setSkin(gfx);
    SB.input.setCursors(model);
    SB.lintPanel.render(lint);
    document.body.classList.add('has-skin');
    var n = { error: 0, warning: 0 };
    lint.forEach(function (l) { if (n[l.level] != null) n[l.level]++; });
    $('status-skin').textContent = model.name + ' · ' + model.files.length + ' files · ' + n.error + ' errors, ' + n.warning + ' warnings';
    if (!opts.keepState) message('');
    SB.bus.emit('skin', model, lint);
    dirty = true;
    readyPending = true;
    return model;
  }

  function getBytes(url) {
    return new Promise(function (resolve, reject) {
      var x = new XMLHttpRequest();
      x.open('GET', url);
      x.responseType = 'arraybuffer';
      x.onload = function () {
        if (x.status >= 200 && x.status < 300) resolve(new Uint8Array(x.response));
        else reject(new Error('HTTP ' + x.status + ' for ' + url));
      };
      x.onerror = function () { reject(new Error('could not fetch ' + url)); };
      x.send();
    });
  }

  function showTab(t) {
    document.querySelectorAll('.tabs button').forEach(function (b) { b.classList.toggle('on', b.dataset.tab === t); });
    document.querySelectorAll('.panel').forEach(function (p) { p.classList.toggle('on', p.id === 'panel-' + t); });
    SB.bus.emit('tab', t);
  }

  function frame(now) {
    var dt = last ? Math.min(0.1, (now - last) / 1000) : 0;
    last = now;
    S.tick(dt);
    var t = S.freeze ? 1.37 : now / 1000;
    SB.vis.update(dt, t, S);
    if (app.gfx && (!S.freeze || dirty)) {
      SB.stage.render(S.freeze ? 0 : now);
      dirty = false;
      if (readyPending) { readyPending = false; document.body.dataset.ready = '1'; }
    }
    root.requestAnimationFrame(frame);
  }

  function keys(e) {
    if (e.target && /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
    var k = e.key, mod = e.ctrlKey || e.metaKey;
    if (mod && (k === 'o' || k === 'O')) { e.preventDefault(); $('file-skin').click(); return; }
    if (mod && (k === 's' || k === 'S')) { e.preventDefault(); SB.toolbar.exportPNG(); return; }
    if (mod || e.altKey) return;
    var zooms = { '1': 1, '2': 1.5, '3': 1.75, '4': 2, '5': 3 };
    var act = {
      z: function () { S.step(-1); }, x: S.doPlay, c: S.doPause, v: S.doStop, b: function () { S.step(1); },
      s: function () { S.shuffle = !S.shuffle; }, r: function () { S.repeat = !S.repeat; },
      g: function () { S.win.eq.visible = !S.win.eq.visible; }, e: function () { S.win.pl.visible = !S.win.pl.visible; },
      w: function () { var a = S.active; S.win[a].shade = !S.win[a].shade; },
      i: function () { S.forceActive = { auto: 'active', active: 'inactive', inactive: 'auto' }[S.forceActive]; },
      p: function () { S.showAllPressed = !S.showAllPressed; }, f: function () { S.freeze = !S.freeze; },
      o: function () { S.regionOutline = !S.regionOutline; }, h: function () { S.hitAreas = !S.hitAreas; }
    };
    var lk = k.toLowerCase();
    if (zooms[k]) SB.toolbar.setZoom(zooms[k]);
    else if (k === '+' || k === '=') SB.toolbar.setZoom(SB.stage.zoom + 0.25);
    else if (k === '-' || k === '_') SB.toolbar.setZoom(SB.stage.zoom - 0.25);
    else if (act[lk]) act[lk]();
    else return;
    e.preventDefault();
    S.changed();
  }

  function boot() {
    var params = new URLSearchParams(root.location.search);
    S.applyParams(params);
    if (params.get('region') === '0') S.regionOn = false;
    SB.stage.init($('stage'));
    SB.input.init($('stage'));
    SB.toolbar.init(params);
    SB.drop.init();
    SB.lintPanel.init();
    SB.inspector.init();
    SB.statePanel.init();
    SB.watch.state.onStatus = function (msg, live) {
      $('status-watch').textContent = msg;
      $('status-watch').classList.toggle('live', !!live);
    };
    document.querySelectorAll('.tabs button').forEach(function (b) { b.addEventListener('click', function () { showTab(b.dataset.tab); }); });
    if (params.get('tab')) showTab(params.get('tab'));
    document.addEventListener('keydown', keys);
    SB.bus.on('state', function () { dirty = true; });

    var skin = params.get('skin');
    if (skin) {
      if (root.location.protocol === 'file:') {
        error('?skin= needs the page to be served over http (browsers block fetch() on file://). Drop the file instead.');
        document.body.dataset.ready = '1';
      } else {
        message('loading ' + skin + '…');
        getBytes(skin).then(function (u8) {
          return loadArchive(decodeURIComponent(skin.split('/').pop().split('?')[0]), u8);
        }).then(function (m) { if (!m) document.body.dataset.ready = '1'; })
          .catch(function (e) { error(e); document.body.dataset.ready = '1'; });
      }
    } else {
      document.body.dataset.ready = '1';
    }
    root.requestAnimationFrame(frame);
  }

  app.loadArchive = loadArchive;
  app.loadFiles = loadFiles;
  app.message = message;
  app.error = error;
  app.showTab = showTab;
  SB.app = app;

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})(typeof window !== 'undefined' ? window : globalThis);
