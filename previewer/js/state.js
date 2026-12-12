/* All UI/player state for the preview, plus transport actions and URL parsing. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var clamp = SB.util.clamp;

  var TRACKS = [
    ['Northbound Static', 'Glass Harbour', 214], ['Lowercase Avenue', 'Paper Satellites', 187],
    ['Mira Holt', 'Tidewater (Long Version)', 402], ['Nine Volt Choir', 'Bench Test', 163],
    ['The Quiet Margins', 'Second Floor Lights', 251], ['Kettle & Wire', 'Copper Morning', 199],
    ['Alder Grey', 'Signal To Noise', 276], ['Pixel Orchard', 'Eight-Bit Lullaby', 142],
    ['Dune Telegraph', 'Static Bloom', 233], ['Saltmarsh Radio', 'Night Shift', 318],
    ['Hollow Cartographers', 'Maps Without Edges', 265], ['June Halverson', 'Small Hours', 208],
    ['Velvet Lathe', 'Spindle', 176], ['The Ninth Draft', 'Rewrite', 224],
    ['Orbit Cafe', 'Decaf Supernova', 241], ['Marrow & Moss', 'Undergrowth', 289],
    ['Lumen Drive', 'Long Exposure', 302], ['Basement Planetarium', 'Fold-Out Stars', 197],
    ['Tin Roof Theory', 'Rain Data', 183], ['Copperline', 'Last Bus Home', 260]
  ];

  var S = {
    // windows
    win: {
      main: { x: 0, y: 0, shade: false, visible: true },
      eq: { x: 0, y: 116, shade: false, visible: true },
      pl: { x: 0, y: 232, shade: false, visible: true, a: 0, b: 0 }
    },
    zorder: ['pl', 'eq', 'main'],
    active: 'main',
    forceActive: 'auto',          // auto | active | inactive
    // player
    play: 'stop',                 // stop | play | pause
    stereo: true,
    time: 0,
    remaining: false,
    volume: 0.78,
    balance: 0,
    shuffle: false,
    repeat: false,
    kbps: 128, khz: 44,
    // eq
    eqOn: true, eqAuto: false, preamp: 0,
    bands: [3, 5, 4, 1, -2, -3, -1, 2, 4, 5],
    // vis
    visMode: 'spectrum',          // spectrum | osc | off
    oscStyle: 'lines',            // dots | lines | solid
    // clutterbar toggles
    clutter: { a: false, d: false },
    // playlist
    tracks: TRACKS.map(function (t) { return { artist: t[0], title: t[1], len: t[2] }; }),
    current: 0,
    selected: {},
    scroll: 0,
    plMenu: null,                 // {name, hover}
    // interaction
    pressed: null,                // {win, id}
    pressedInside: true,
    drag: null,                   // {kind:'volume'|'balance'|'seek', value}
    showAllPressed: false,
    freeze: false,
    regionOutline: false,
    regionRule: 'evenodd',
    regionOn: true,
    hitAreas: false,
    skinCursors: true,
    highlight: null,              // {win, rects:[]}
    audioFile: null
  };

  S.track = function () { return S.tracks[S.current] || { artist: '', title: '', len: 0 }; };
  S.duration = function () { return SB.audio && SB.audio.active() ? SB.audio.duration() : S.track().len; };
  S.trackTitle = function (i) {
    var t = S.tracks[i == null ? S.current : i];
    if (!t) return '';
    return t.artist ? t.artist + ' - ' + t.title : t.title;
  };
  S.isActive = function (w) {
    if (S.forceActive === 'active') return true;
    if (S.forceActive === 'inactive') return false;
    return S.active === w;
  };
  S.isPressed = function (win, id) {
    if (S.showAllPressed) return true;
    return !!S.pressed && S.pressed.win === win && S.pressed.id === id && S.pressedInside;
  };
  S.changed = function () { SB.bus.emit('state'); };

  function setActive(w) {
    S.active = w;
    S.zorder = S.zorder.filter(function (k) { return k !== w; }).concat([w]);
  }
  S.setActive = setActive;

  // --- transport
  S.doPlay = function () {
    if (S.play === 'play') S.time = 0;
    S.play = 'play';
    if (SB.audio && SB.audio.active()) SB.audio.play(S.time);
    S.changed();
  };
  S.doPause = function () {
    if (S.play === 'stop') return;
    S.play = S.play === 'pause' ? 'play' : 'pause';
    if (SB.audio && SB.audio.active()) { if (S.play === 'pause') SB.audio.pause(); else SB.audio.play(); }
    S.changed();
  };
  S.doStop = function () {
    S.play = 'stop'; S.time = 0;
    if (SB.audio && SB.audio.active()) SB.audio.stop();
    S.changed();
  };
  S.step = function (dir) {
    var n = S.tracks.length;
    if (!n) return;
    if (S.shuffle && dir > 0) S.current = Math.floor(Math.random() * n);
    else S.current = (S.current + dir + n) % n;
    S.time = 0;
    if (SB.audio && SB.audio.active()) SB.audio.detach();
    S.changed();
  };
  S.seek = function (p) {
    S.time = clamp(p, 0, 1) * S.duration();
    if (SB.audio && SB.audio.active()) SB.audio.seek(S.time);
    S.changed();
  };
  S.setVolume = function (v) { S.volume = clamp(v, 0, 1); if (SB.audio) SB.audio.apply(); };
  S.setBalance = function (b) {
    b = clamp(b, -1, 1);
    if (Math.abs(b) < SB.layout.main.balanceSnap) b = 0;
    S.balance = b;
    if (SB.audio) SB.audio.apply();
  };

  // Advance the simulated clock.
  S.tick = function (dt) {
    if (S.freeze) return;
    if (SB.audio && SB.audio.active()) {
      S.time = SB.audio.time();
      return;
    }
    if (S.play !== 'play') return;
    S.time += dt;
    var d = S.duration();
    if (d && S.time >= d) {
      if (S.repeat) S.time = 0;
      else { S.step(1); S.play = 'play'; }
    }
  };

  // --- URL params: state=play,mono,inactive,shade,shade-main,shade-eq,shade-pl,pressed,noeq,nopl,osc,dots,solid,visoff,remaining,outline
  S.applyParams = function (q) {
    var tokens = (q.get('state') || '').split(/[,\s+]+/).filter(Boolean);
    tokens.forEach(function (t) {
      t = t.toLowerCase();
      if (t === 'play' || t === 'playing') S.play = 'play';
      else if (t === 'pause' || t === 'paused') S.play = 'pause';
      else if (t === 'stop' || t === 'stopped') S.play = 'stop';
      else if (t === 'mono') S.stereo = false;
      else if (t === 'stereo') S.stereo = true;
      else if (t === 'active') S.forceActive = 'active';
      else if (t === 'inactive') S.forceActive = 'inactive';
      else if (t === 'shade') { S.win.main.shade = S.win.eq.shade = S.win.pl.shade = true; }
      else if (t.indexOf('shade-') === 0 && S.win[t.slice(6)]) S.win[t.slice(6)].shade = true;
      else if (t === 'pressed') S.showAllPressed = true;
      else if (t === 'noeq') S.win.eq.visible = false;
      else if (t === 'nopl') S.win.pl.visible = false;
      else if (t === 'osc') S.visMode = 'osc';
      else if (t === 'spectrum') S.visMode = 'spectrum';
      else if (t === 'visoff') S.visMode = 'off';
      else if (t === 'dots' || t === 'lines' || t === 'solid') S.oscStyle = t;
      else if (t === 'remaining') S.remaining = true;
      else if (t === 'outline') S.regionOutline = true;
      else if (t === 'shuffle') S.shuffle = true;
      else if (t === 'repeat') S.repeat = true;
      else if (t === 'eqoff') S.eqOn = false;
      else if (t === 'auto') S.eqAuto = true;
      else if (t === 'hit') S.hitAreas = true;
      else if (t === 'nonzero') S.regionRule = 'nonzero';
    });
    if (q.get('time') != null) S.time = parseFloat(q.get('time')) || 0;
    else if (S.play !== 'stop') S.time = 83;
    if (q.get('vol') != null) S.volume = clamp(parseFloat(q.get('vol')) / 100, 0, 1);
    if (q.get('bal') != null) S.balance = clamp(parseFloat(q.get('bal')) / 100, -1, 1);
    var pls = /^(\d+)x(\d+)$/.exec(q.get('plsize') || '');
    if (pls) { S.win.pl.a = +pls[1]; S.win.pl.b = +pls[2]; }
    if (q.get('freeze') === '1') S.freeze = true;
    S.selected = { 2: true };
    S.current = 0;
  };

  SB.state = S;
})(typeof window !== 'undefined' ? window : globalThis);
