/* State panel: force titlebar state, shade modes, playback state, visualizer
   and debugging toggles. Controls re-sync whenever the state changes. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var S, syncers = [];

  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === 'text') e.textContent = attrs[k]; else if (k === 'cls') e.className = attrs[k]; else e.setAttribute(k, attrs[k]);
    });
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }

  function section(title, rows) { return el('div', { cls: 'form-section' }, [el('h3', { text: title })].concat(rows)); }
  function row(label, ctl) { return el('div', { cls: 'form-row' }, [el('span', { cls: 'lbl', text: label })].concat(ctl)); }

  function seg(options, get, set) {
    var box = el('div', { cls: 'seg' });
    var btns = options.map(function (o) {
      var b = el('button', { type: 'button', text: o[1] });
      b.addEventListener('click', function () { set(o[0]); S.changed(); });
      box.appendChild(b);
      return b;
    });
    syncers.push(function () { var v = get(); btns.forEach(function (b, i) { b.classList.toggle('on', options[i][0] === v); }); });
    return box;
  }

  function check(label, get, set) {
    var inp = el('input', { type: 'checkbox' });
    inp.addEventListener('change', function () { set(inp.checked); S.changed(); });
    syncers.push(function () { inp.checked = !!get(); });
    return el('label', { cls: 'check' }, [inp, label]);
  }

  function range(min, max, step, get, set, fmt) {
    var inp = el('input', { type: 'range', min: min, max: max, step: step });
    var out = el('span', { cls: 'muted small mono' });
    inp.addEventListener('input', function () { set(+inp.value); S.changed(); });
    syncers.push(function () { if (document.activeElement !== inp) inp.value = get(); out.textContent = fmt(get()); });
    return [inp, out];
  }

  function num(min, max, get, set) {
    var inp = el('input', { type: 'number', min: min, max: max, step: 1 });
    inp.addEventListener('input', function () { if (inp.value !== '') { set(+inp.value); S.changed(); } });
    syncers.push(function () { if (document.activeElement !== inp) inp.value = get(); });
    return inp;
  }

  function button(label, fn) {
    var b = el('button', { type: 'button', text: label });
    b.addEventListener('click', function () { fn(); S.changed(); });
    return b;
  }

  function build() {
    var f = document.getElementById('state-form');
    var W = S.win;
    f.appendChild(section('Windows', [
      row('Title bars', [seg([['auto', 'by focus'], ['active', 'all active'], ['inactive', 'all inactive']], function () { return S.forceActive; }, function (v) { S.forceActive = v; })]),
      row('Shade', [check('main', function () { return W.main.shade; }, function (v) { W.main.shade = v; }),
        check('EQ', function () { return W.eq.shade; }, function (v) { W.eq.shade = v; }),
        check('playlist', function () { return W.pl.shade; }, function (v) { W.pl.shade = v; })]),
      row('Visible', [check('EQ', function () { return W.eq.visible; }, function (v) { W.eq.visible = v; }),
        check('playlist', function () { return W.pl.visible; }, function (v) { W.pl.visible = v; })]),
      row('PL size', [num(0, 40, function () { return W.pl.a; }, function (v) { W.pl.a = Math.max(0, v | 0); }), '×',
        num(0, 40, function () { return W.pl.b; }, function (v) { W.pl.b = Math.max(0, v | 0); }),
        el('span', { cls: 'muted small', text: '+25 / +29 px steps' })]),
      row('', [button('Re-dock windows', function () {
        var d = SB.layout.dock;
        ['main', 'eq', 'pl'].forEach(function (k) { W[k].x = d[k][0]; W[k].y = d[k][1]; });
      })])
    ]));
    f.appendChild(section('Playback', [
      row('State', [seg([['stop', 'stopped'], ['play', 'playing'], ['pause', 'paused']], function () { return S.play; }, function (v) {
        if (v === 'play') { if (S.play === 'pause') S.doPause(); else if (S.play !== 'play') S.doPlay(); }
        else if (v === 'pause') { if (S.play === 'stop') { S.doPlay(); } if (S.play === 'play') S.doPause(); }
        else S.doStop();
      })]),
      row('Channels', [seg([[true, 'stereo'], [false, 'mono']], function () { return S.stereo; }, function (v) { S.stereo = v; })]),
      row('Time', range(0, 1, 0.001, function () { var d = S.duration(); return d ? S.time / d : 0; }, function (v) { S.seek(v); },
        function () { return SB.util.fmtTime(S.time) + ' / ' + SB.util.fmtTime(S.duration()); })),
      row('', [check('show remaining (-)', function () { return S.remaining; }, function (v) { S.remaining = v; })]),
      row('Volume', range(0, 1, 0.01, function () { return S.volume; }, function (v) { S.setVolume(v); }, function (v) { return Math.round(v * 100) + '%'; })),
      row('Balance', range(-1, 1, 0.01, function () { return S.balance; }, function (v) { S.setBalance(v); }, function (v) { return v === 0 ? 'center' : Math.round(Math.abs(v) * 100) + '% ' + (v < 0 ? 'L' : 'R'); })),
      row('Toggles', [check('shuffle', function () { return S.shuffle; }, function (v) { S.shuffle = v; }),
        check('repeat', function () { return S.repeat; }, function (v) { S.repeat = v; }),
        check('EQ on', function () { return S.eqOn; }, function (v) { S.eqOn = v; }),
        check('auto', function () { return S.eqAuto; }, function (v) { S.eqAuto = v; })]),
      row('', [button('Flat EQ', function () { S.bands = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]; S.preamp = 0; })])
    ]));
    f.appendChild(section('Visualizer', [
      row('Mode', [seg([['spectrum', 'spectrum'], ['osc', 'oscilloscope'], ['off', 'off']], function () { return S.visMode; }, function (v) { S.visMode = v; })]),
      row('Scope', [seg([['dots', 'dots'], ['lines', 'lines'], ['solid', 'solid']], function () { return S.oscStyle; }, function (v) { S.oscStyle = v; })])
    ]));
    f.appendChild(section('Inspect', [
      row('', [check('show all pressed sprites', function () { return S.showAllPressed; }, function (v) { S.showAllPressed = v; })]),
      row('', [check('freeze animation', function () { return S.freeze; }, function (v) { S.freeze = v; })]),
      row('Region', [check('apply', function () { return S.regionOn; }, function (v) { S.regionOn = v; }),
        check('outline', function () { return S.regionOutline; }, function (v) { S.regionOutline = v; }),
        seg([['evenodd', 'even-odd'], ['nonzero', 'nonzero']], function () { return S.regionRule; }, function (v) { S.regionRule = v; })]),
      row('', [check('show hit areas', function () { return S.hitAreas; }, function (v) { S.hitAreas = v; })]),
      row('', [check('use skin cursors (.cur)', function () { return S.skinCursors; }, function (v) { S.skinCursors = v; })])
    ]));
  }

  var pending = false;
  function sync() {
    if (pending) return;
    pending = true;
    (root.requestAnimationFrame || setTimeout)(function () { pending = false; syncers.forEach(function (fn) { fn(); }); });
  }

  function init() {
    S = SB.state;
    build();
    syncers.forEach(function (fn) { fn(); });
    SB.bus.on('state', sync);
    setInterval(sync, 500); // time display while playing
  }

  SB.statePanel = { init: init, sync: sync };
})(typeof window !== 'undefined' ? window : globalThis);
