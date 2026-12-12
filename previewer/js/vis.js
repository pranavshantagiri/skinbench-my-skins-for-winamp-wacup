/* Visualizer: a simulated signal (deterministic in time, so frozen screenshots
   are reproducible) or real analyser data when an audio file is playing. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var L = function () { return SB.layout.vis; };

  var N = 19, OSC = 76;
  var bars = new Float32Array(N), peaks = new Float32Array(N), peakHold = new Float32Array(N);
  var osc = new Float32Array(OSC);
  var freqBuf = null, timeBuf = null;

  function hash(n) { var x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }

  // Simulated spectrum height (0..16) for bar i at time t (s).
  function simBar(i, t) {
    var beat = Math.pow(Math.max(0, Math.sin(t * Math.PI * 2 * 2.05)), 6);
    var shape = 13 - i * 0.42 + 2.5 * Math.sin(i * 0.9 + 0.7);
    var wob = 2.4 * Math.sin(t * (3.1 + i * 0.37) + i) + 1.6 * Math.sin(t * (7.3 - i * 0.21) + i * 2.3);
    var n = hash(Math.floor(t * 12) * 31 + i) * 3;
    var v = shape + wob + n + beat * (i < 6 ? 5 : 2);
    return Math.max(0, Math.min(16, v));
  }
  function simOsc(x, t) {
    var p = x / OSC * Math.PI * 2;
    return 0.55 * Math.sin(p * 2 + t * 9) * Math.sin(t * 1.7 + x * 0.02) + 0.25 * Math.sin(p * 7 - t * 13) + 0.12 * Math.sin(p * 17 + t * 5);
  }

  function update(dt, t, S) {
    var playing = S.play === 'play';
    var A = SB.audio && SB.audio.active() ? SB.audio.analyser() : null;
    var target = new Float32Array(N);
    if (A && playing) {
      if (!freqBuf || freqBuf.length !== A.frequencyBinCount) { freqBuf = new Uint8Array(A.frequencyBinCount); timeBuf = new Uint8Array(A.fftSize); }
      A.getByteFrequencyData(freqBuf);
      A.getByteTimeDomainData(timeBuf);
      var nyq = A.context.sampleRate / 2, bins = freqBuf.length;
      for (var i = 0; i < N; i++) {
        var f0 = 60 * Math.pow(16000 / 60, i / N), f1 = 60 * Math.pow(16000 / 60, (i + 1) / N);
        var b0 = Math.floor(f0 / nyq * bins), b1 = Math.max(b0 + 1, Math.ceil(f1 / nyq * bins));
        var m = 0;
        for (var b = b0; b < b1 && b < bins; b++) m = Math.max(m, freqBuf[b]);
        target[i] = Math.min(16, m / 255 * 18);
      }
      for (var x = 0; x < OSC; x++) osc[x] = (timeBuf[Math.floor(x * timeBuf.length / OSC / 2)] - 128) / 128;
    } else if (playing || S.freeze && S.play !== 'stop') {
      for (var j = 0; j < N; j++) target[j] = simBar(j, t);
      for (var k = 0; k < OSC; k++) osc[k] = simOsc(k, t);
    } else {
      for (var q = 0; q < OSC; q++) osc[q] = 0;
    }
    if (S.freeze) {
      // Static, reproducible frame
      for (var f = 0; f < N; f++) { bars[f] = target[f]; peaks[f] = target[f] > 0 ? Math.min(16, target[f] + 1 + hash(f) * 2) : 0; }
      return;
    }
    var vl = L();
    for (var n = 0; n < N; n++) {
      if (target[n] >= bars[n]) bars[n] = target[n];
      else bars[n] = Math.max(target[n], bars[n] - vl.barFallPerSec * dt);
      if (bars[n] >= peaks[n]) { peaks[n] = bars[n]; peakHold[n] = vl.peakHoldMs / 1000; }
      else if (peakHold[n] > 0) peakHold[n] -= dt;
      else peaks[n] = Math.max(0, peaks[n] - vl.peakFallPerSec * dt);
    }
  }

  function background(ctx, g, x, y, w, h) {
    ctx.fillStyle = g.vis[0];
    ctx.fillRect(x, y, w, h);
    ctx.fillStyle = g.vis[1];
    for (var yy = 1; yy < h; yy += 2) for (var xx = 0; xx < w; xx += 2) ctx.fillRect(x + xx, y + yy, 1, 1);
  }

  // Main window visualizer, 76x16.
  function drawMain(ctx, g, r, S) {
    if (S.visMode === 'off') return;
    var x = r[0], y = r[1], w = r[2], h = r[3];
    background(ctx, g, x, y, w, h);
    if (S.visMode === 'spectrum') {
      var vl = L();
      for (var i = 0; i < N; i++) {
        var bh = Math.round(bars[i]), bx = x + i * (vl.barW + vl.gap);
        for (var row = h - bh; row < h; row++) {
          ctx.fillStyle = g.vis[2 + row];
          ctx.fillRect(bx, y + row, vl.barW, 1);
        }
        var pk = Math.round(peaks[i]);
        if (pk > 0 && S.play !== 'stop') {
          ctx.fillStyle = g.vis[23];
          ctx.fillRect(bx, y + h - pk, vl.barW, 1);
        }
      }
    } else {
      var rows = SB.layout.oscRows, prev = null;
      for (var xx = 0; xx < w; xx++) {
        var v = osc[Math.floor(xx * OSC / w)];
        var yy = Math.max(0, Math.min(h - 1, Math.round(h / 2 - v * h / 2)));
        var a = yy, b = yy;
        if (S.oscStyle === 'lines' && prev != null) { a = Math.min(prev, yy); b = Math.max(prev, yy); }
        else if (S.oscStyle === 'solid') { a = Math.min(yy, h / 2); b = Math.max(yy, h / 2 - 1); }
        for (var p = a; p <= b; p++) {
          ctx.fillStyle = g.vis[18 + rows[p]];
          ctx.fillRect(x + xx, y + p, 1, 1);
        }
        prev = yy;
      }
    }
  }

  // Tiny vis used by the main window shade bar (38x5). [U]
  function drawMini(ctx, g, r, S) {
    if (S.visMode === 'off') return;
    var x = r[0], y = r[1], w = r[2], h = r[3];
    ctx.fillStyle = g.vis[0];
    ctx.fillRect(x, y, w, h);
    if (S.visMode === 'spectrum') {
      for (var i = 0; i < Math.floor(w / 2); i++) {
        var bh = Math.round(bars[Math.floor(i * N / (w / 2))] / 16 * h);
        for (var row = h - bh; row < h; row++) {
          ctx.fillStyle = g.vis[2 + Math.round(row * 15 / (h - 1))];
          ctx.fillRect(x + i * 2, y + row, 1, 1);
        }
      }
    } else {
      for (var xx = 0; xx < w; xx++) {
        var v = osc[Math.floor(xx * OSC / w)];
        var yy = Math.max(0, Math.min(h - 1, Math.round((h - 1) / 2 - v * (h - 1) / 2)));
        ctx.fillStyle = g.vis[18];
        ctx.fillRect(x + xx, y + yy, 1, 1);
      }
    }
  }

  function cycleMode(S) {
    S.visMode = { spectrum: 'osc', osc: 'off', off: 'spectrum' }[S.visMode];
  }

  SB.vis = { update: update, drawMain: drawMain, drawMini: drawMini, cycleMode: cycleMode, bars: bars, peaks: peaks };
})(typeof window !== 'undefined' ? window : globalThis);
