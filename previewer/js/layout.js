/* Destination rectangles ([x, y, w, h] in window pixels) and every tunable
   number the renderers use. Anything marked [U] is uncertain in the spec;
   tune it here and nowhere else. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  var main = {
    size: [275, 116],
    shadeSize: [275, 14],
    bg: [0, 0, 275, 116],
    title: [0, 0, 275, 14],
    options: [6, 3, 9, 9],
    minimize: [244, 3, 9, 9],
    shade: [254, 3, 9, 9],
    close: [264, 3, 9, 9],
    clutter: [10, 22, 8, 43],
    clutterO: [10, 25, 8, 8],
    clutterA: [10, 33, 8, 7],
    clutterI: [10, 40, 8, 7],
    clutterD: [10, 47, 8, 8],
    clutterV: [10, 55, 8, 7],
    prev: [16, 88, 23, 18],
    play: [39, 88, 23, 18],
    pause: [62, 88, 23, 18],
    stop: [85, 88, 23, 18],
    next: [108, 88, 22, 18],
    eject: [136, 89, 22, 16],
    shuffle: [164, 89, 47, 15],
    repeat: [210, 89, 28, 15],
    eqToggle: [219, 58, 23, 12],
    plToggle: [242, 58, 23, 12],
    posbar: [16, 72, 248, 10],
    posThumb: { x0: 16, travel: 219, y: 72, w: 29, h: 10 },
    volume: [107, 57, 68, 13],
    volThumb: { x0: 107, travel: 54, y: 58, w: 14, h: 11 },        // y [U]
    balance: [177, 57, 38, 13],
    balThumb: { x0: 177, travel: 24, y: 58, w: 14, h: 11 },        // y [U]
    balanceSnap: 0.08,                                             // [U] snaps to centre within this
    stereo: [239, 41, 29, 12],
    mono: [212, 41, 27, 12],
    playpaus: [26, 28, 9, 9],
    work: [24, 28, 3, 9],                                          // [U]
    digits: [48, 26, 51, 13],                                      // union, for highlighting
    digitX: [48, 60, 78, 90],
    digitY: 26,
    minus: [36, 26, 9, 13],                                        // nums_ex minus cell [U]
    minusSlice: [36, 32, 5, 1],                                    // numbers.bmp minus slice [U]
    timeArea: [36, 26, 63, 13],
    marquee: [111, 27, 154, 6],
    kbps: [111, 43, 15, 6],
    khz: [156, 43, 10, 6],
    vis: [24, 43, 76, 16],
    marqueeStepMs: 200,                                            // [U] one 5 px step per tick
    marqueeSep: '  ***  ',
    blinkMs: 500                                                   // [U] paused time blink half-period
  };

  var mainShade = {
    title: [0, 0, 275, 14],
    options: [6, 3, 9, 9],
    minimize: [244, 3, 9, 9],
    unshade: [254, 3, 9, 9],
    close: [264, 3, 9, 9],
    seek: [226, 4, 17, 7],                                         // [U]
    seekThumb: { x0: 226, travel: 14, y: 4, w: 3, h: 7 },          // [U]
    // Time in text.bmp glyphs [U]
    timeMinus: [125, 4], timeX: [130, 135, 145, 150], timeY: 4,
    vis: [79, 5, 38, 5],                                           // [U]
    // Invisible transport hit areas painted into the shade bar art [U]
    prev: [169, 2, 8, 8], play: [177, 2, 10, 8], pause: [187, 2, 10, 8],
    stop: [197, 2, 9, 8], next: [206, 2, 8, 8], eject: [216, 2, 9, 8]
  };

  var eq = {
    size: [275, 116],
    shadeSize: [275, 14],
    bg: [0, 0, 275, 116],
    title: [0, 0, 275, 14],
    close: [264, 3, 9, 9],
    shade: [254, 3, 9, 9],
    on: [14, 18, 26, 12],
    auto: [40, 18, 32, 12],
    presets: [217, 18, 44, 12],
    sliderY: 38, sliderW: 14, sliderH: 63,
    preampX: 21,
    bandX0: 78, bandStep: 18,
    sliders: [21, 38, 237, 63],                                    // union, for highlighting
    thumbTravel: 51,
    graph: [86, 17, 113, 19],
    graphRange: 18,                                                // rows 0..18 of the graph used
    bands: ['60', '170', '310', '600', '1K', '3K', '6K', '12K', '14K', '16K']
  };

  var eqShade = {
    title: [0, 0, 275, 14],
    unshade: [254, 3, 9, 9],
    close: [264, 3, 9, 9],
    volume: [61, 4, 97, 7],                                        // [U]
    balance: [164, 4, 43, 7]                                       // [U]
  };

  /* Playlist: everything depends on the current size. W = 275 + 25a, H = 116 + 29b. */
  var pl = {
    minW: 275, minH: 116, stepW: 25, stepH: 29,
    shadeH: 14,
    rowH: 13,                      // [U] track row height
    fontPx: 9,                     // [U] font size used for the track list
    size: function (a, b) { return [275 + 25 * a, 116 + 29 * b]; },
    rects: function (W, H) {
      return {
        tl: [0, 0, 25, 20],
        title: [Math.floor((W - 100) / 2), 0, 100, 20],
        tr: [W - 25, 0, 25, 20],
        top: [25, 0, W - 50, 20],
        left: [0, 20, 12, H - 58],
        right: [W - 20, 20, 20, H - 58],
        bl: [0, H - 38, 125, 38],
        br: [W - 150, H - 38, 150, 38],
        vis: W >= 350 ? [W - 225, H - 38, 75, 38] : null,
        list: [12, 20, W - 32, H - 58],
        close: [W - 11, 3, 9, 9],
        shade: [W - 20, 3, 9, 9],
        scroll: [W - 15, 20, 8, H - 58],                           // thumb travels inside
        grip: [W - 20, H - 20, 20, 20],
        // bottom-bar buttons (hit areas) [U]
        add: [14, H - 30, 22, 18], rem: [43, H - 30, 22, 18], sel: [72, H - 30, 22, 18],
        misc: [101, H - 30, 22, 18], list_: [W - 44, H - 30, 22, 18],
        // bottom-right info text [U]
        info: [W - 143, H - 28], miniTime: [W - 87, H - 15],
        // mini transport hit areas [U]
        mprev: [W - 144, H - 16, 8, 7], mplay: [W - 138, H - 16, 8, 7], mpause: [W - 128, H - 16, 9, 7],
        mstop: [W - 118, H - 16, 8, 7], mnext: [W - 109, H - 16, 8, 7], meject: [W - 100, H - 16, 9, 7]
      };
    },
    shadeRects: function (W) {
      return {
        left: [0, 0, 25, 14], right: [W - 50, 0, 50, 14], fill: [25, 0, W - 75, 14],
        unshade: [W - 20, 3, 9, 9], close: [W - 11, 3, 9, 9], grip: [W - 29, 0, 9, 14],
        text: [5, 4]                                               // [U]
      };
    }
  };

  // Docked start positions
  var dock = { main: [0, 0], eq: [0, 116], pl: [0, 232] };

  var oscRows = [3, 3, 2, 2, 1, 1, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4]; // [U] osc colour per row
  var vis = { bars: 19, barW: 3, gap: 1, peakFallPerSec: 12, barFallPerSec: 40, peakHoldMs: 300 }; // [U] dynamics

  SB.layout = { main: main, mainShade: mainShade, eq: eq, eqShade: eqShade, pl: pl, dock: dock, oscRows: oscRows, vis: vis, snap: 10 };

  // Resolve an element key like "main.prev" or "pl.close" to a rect for the given playlist size.
  SB.layout.resolve = function (el, plW, plH) {
    if (!el) return null;
    var dot = el.indexOf('.'), grp = el.slice(0, dot), name = el.slice(dot + 1);
    if (grp === 'pl') {
      var r = pl.rects(plW, plH);
      if (name.indexOf('menu.') === 0) return r[{ add: 'add', rem: 'rem', sel: 'sel', misc: 'misc', list: 'list_' }[name.slice(5)]];
      if (name === 'tfill') return r.top;
      return r[name] || null;
    }
    if (grp === 'plShade') return pl.shadeRects(plW)[name] || null;
    var tbl = { main: main, mainShade: mainShade, eq: eq, eqShade: eqShade }[grp];
    var v = tbl && tbl[name];
    if (!v) return null;
    if (Array.isArray(v)) return v.length === 4 ? v : null;
    if (v.x0 != null) return [v.x0, v.y, v.travel + v.w, v.h];
    return null;
  };
})(typeof window !== 'undefined' ? window : globalThis);
