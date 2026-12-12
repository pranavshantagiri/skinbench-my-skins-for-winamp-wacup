/* Top bar: open/watch buttons, zoom controls, background, export. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var $ = function (id) { return document.getElementById(id); };
  var PRESETS = ['1', '1.5', '1.75', '2', '3'];
  var BG = { black: '#000000', white: '#ffffff', teal: '#008080' };

  var prefs = { zoom: 2, mode: 'css', smooth: false, bg: 'checker', bgColor: '#3a4a5a' };

  function save() { try { localStorage.setItem('skinbench.prefs', JSON.stringify(prefs)); } catch (e) { /* file:// may refuse */ } }
  function load() {
    try { var p = JSON.parse(localStorage.getItem('skinbench.prefs') || 'null'); if (p) Object.keys(prefs).forEach(function (k) { if (p[k] != null) prefs[k] = p[k]; }); } catch (e) { /* ignore */ }
  }

  function setZoom(z, persist) {
    z = Math.round(SB.util.clamp(+z || 1, 0.25, 8) * 100) / 100;
    prefs.zoom = z;
    SB.stage.zoom = z;
    var s = String(z);
    $('zoom-preset').value = PRESETS.indexOf(s) >= 0 ? s : 'custom';
    $('zoom-num').value = s;
    info();
    if (persist !== false) save();
    SB.state.changed();
  }

  function info() {
    var d = SB.stage.dpr();
    $('dpr-info').textContent = 'DPR ' + (Math.round(d * 100) / 100) + ' · 1 skin px = ' + (Math.round(SB.stage.devScale() * 1000) / 1000) + ' device px';
  }

  function applyBg() {
    var wrap = $('stage-wrap');
    wrap.classList.toggle('bg-checker', prefs.bg === 'checker');
    wrap.style.backgroundColor = prefs.bg === 'checker' ? '' : (prefs.bg === 'custom' ? prefs.bgColor : BG[prefs.bg]);
    $('bg-select').value = prefs.bg;
    $('bg-color').value = prefs.bgColor;
    $('bg-color').style.display = prefs.bg === 'custom' ? '' : 'none';
  }
  function bgColor() { return prefs.bg === 'checker' ? null : (prefs.bg === 'custom' ? prefs.bgColor : BG[prefs.bg]); }

  function exportPNG() {
    var c = SB.stage.exportCanvas(bgColor());
    if (!c) { SB.app.message('nothing to export'); return; }
    c.toBlob(function (blob) {
      var a = document.createElement('a');
      var name = (SB.app.model ? SB.app.model.name.replace(/\.(wsz|zip)$/i, '').replace(/[\\/:*?"<>|]+/g, '_') : 'skin');
      a.download = name + '@' + SB.stage.devScale().toFixed(2).replace(/\.?0+$/, '') + 'x.png';
      a.href = URL.createObjectURL(blob);
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    }, 'image/png');
  }

  function init(params) {
    load();
    if (params.get('zoom')) prefs.zoom = parseFloat(params.get('zoom')) || prefs.zoom;
    if (params.get('mode') === 'device' || params.get('mode') === 'css') prefs.mode = params.get('mode');
    if (params.get('smooth') != null) prefs.smooth = params.get('smooth') === '1';
    if (params.get('bg')) {
      var b = params.get('bg');
      if (BG[b] || b === 'checker') prefs.bg = b; else if (/^#?[0-9a-f]{6}$/i.test(b)) { prefs.bg = 'custom'; prefs.bgColor = '#' + b.replace('#', ''); }
    }
    SB.stage.mode = prefs.mode;
    SB.stage.smooth = prefs.smooth;
    $('zoom-mode').value = prefs.mode;
    $('smooth').checked = prefs.smooth;
    setZoom(prefs.zoom, false);
    applyBg();

    $('zoom-preset').addEventListener('change', function () {
      if (this.value === 'custom') { $('zoom-num').focus(); return; }
      setZoom(this.value);
    });
    $('zoom-num').addEventListener('input', function () { if (+this.value > 0) setZoom(this.value); });
    $('zoom-mode').addEventListener('change', function () { prefs.mode = SB.stage.mode = this.value; info(); save(); SB.state.changed(); });
    $('smooth').addEventListener('change', function () { prefs.smooth = SB.stage.smooth = this.checked; save(); SB.state.changed(); });
    $('bg-select').addEventListener('change', function () { prefs.bg = this.value; applyBg(); save(); });
    $('bg-color').addEventListener('input', function () { prefs.bgColor = this.value; applyBg(); save(); });
    $('btn-export').addEventListener('click', exportPNG);
    $('btn-open').addEventListener('click', function () { $('file-skin').click(); });
    $('btn-folder').addEventListener('click', function () { $('file-folder').click(); });
    $('btn-audio').addEventListener('click', function () { $('file-audio').click(); });
    $('btn-watch').addEventListener('click', function () { if (SB.watch.active()) SB.watch.stop(); else SB.watch.pick(); });
    if (!SB.watch.supported()) $('btn-watch').title = 'Not available in this browser (needs the File System Access API, Chrome/Edge). Use Folder… instead.';
    SB.bus.on('watch', function (on) { $('btn-watch').textContent = on ? 'Stop watching' : 'Watch folder'; $('btn-watch').classList.toggle('on', on); });
    // DPR changes when the window moves between monitors or the browser zoom changes
    root.addEventListener('resize', function () { info(); SB.state.changed(); });
  }

  SB.toolbar = { init: init, setZoom: setZoom, exportPNG: exportPNG, prefs: prefs, info: info };
})(typeof window !== 'undefined' ? window : globalThis);
