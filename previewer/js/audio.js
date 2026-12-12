/* Optional real playback: an <audio> element routed through a StereoPanner
   and an AnalyserNode that feeds the visualizer. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var el = null, ac = null, src = null, pan = null, an = null, url = null, attached = false, name = '';

  function ensureGraph() {
    if (ac) return;
    var AC = root.AudioContext || root.webkitAudioContext;
    if (!AC) return;
    ac = new AC();
    src = ac.createMediaElementSource(el);
    pan = ac.createStereoPanner ? ac.createStereoPanner() : null;
    an = ac.createAnalyser();
    an.fftSize = 2048;
    an.smoothingTimeConstant = 0.6;
    var last = src;
    if (pan) { last.connect(pan); last = pan; }
    last.connect(an);
    an.connect(ac.destination);
  }

  function load(file) {
    var S = SB.state;
    if (!el) {
      el = new Audio();
      el.preload = 'auto';
      el.addEventListener('ended', function () { S.play = 'stop'; S.time = 0; S.changed(); });
      el.addEventListener('loadedmetadata', function () {
        var t = S.tracks[S.current];
        if (t && t.audio) t.len = Math.round(el.duration || 0);
        if (el.duration) S.kbps = Math.max(8, Math.min(999, Math.round(file.size * 8 / el.duration / 1000)));
        S.changed();
      });
    }
    if (url) URL.revokeObjectURL(url);
    url = URL.createObjectURL(file);
    el.src = url;
    name = file.name.replace(/\.[^.]+$/, '');
    var parts = name.split(' - ');
    S.tracks.unshift({ artist: parts.length > 1 ? parts[0] : '', title: parts.length > 1 ? parts.slice(1).join(' - ') : name, len: 0, audio: true });
    var sel = {};
    Object.keys(S.selected).forEach(function (k) { sel[+k + 1] = true; });
    S.selected = sel;
    S.current = 0;
    attached = true;
    ensureGraph();
    apply();
    S.time = 0;
    S.doPlay();
  }

  function active() { return attached && !!el && !!(SB.state.tracks[SB.state.current] || {}).audio; }
  function play(t) {
    if (!el) return;
    if (ac && ac.state === 'suspended') ac.resume();
    if (t != null && Math.abs(el.currentTime - t) > 0.5) el.currentTime = t;
    el.play().catch(function () {
      // autoplay blocked (no user gesture yet): show it as paused so Play resumes it
      SB.state.play = 'pause';
      SB.state.changed();
      if (SB.app) SB.app.message('Browser blocked autoplay: press Play to start the audio.');
    });
  }
  function apply() {
    if (!el) return;
    el.volume = SB.state.volume;
    if (pan) pan.pan.value = SB.state.balance;
  }

  SB.audio = {
    load: load, active: active, play: play, apply: apply,
    pause: function () { if (el) el.pause(); },
    stop: function () { if (el) { el.pause(); el.currentTime = 0; } },
    seek: function (t) { if (el) el.currentTime = t; },
    time: function () { return el ? el.currentTime : 0; },
    duration: function () { return el && isFinite(el.duration) ? el.duration : 0; },
    analyser: function () { return an; },
    // moving to a fake track stops the real one
    detach: function () { if (el) el.pause(); }
  };
})(typeof window !== 'undefined' ? window : globalThis);
