/* Watch folder: polls a directory picked with showDirectoryPicker() (or dropped
   in Chrome) every ~750 ms, re-reads only files whose lastModified/size
   changed, and rebuilds the skin while keeping all UI state.
   If the folder holds no bitmaps but does hold a .wsz/.zip, the newest archive
   is watched instead. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var INTERVAL = 750, MAX_FILES = 600, MAX_DEPTH = 3, MAX_SIZE = 8 * 1024 * 1024;
  var SKIP_DIRS = /^(\.git|node_modules|__MACOSX|\.svn)$/i;

  var w = { handle: null, timer: null, busy: false, cache: {}, sig: '', polls: 0, onStatus: null };

  function supported() { return typeof root.showDirectoryPicker === 'function'; }

  function walk(dir, prefix, depth, out) {
    return (async function () {
      for await (var entry of dir.values()) {
        if (out.length >= MAX_FILES) break;
        if (entry.kind === 'directory') {
          if (depth < MAX_DEPTH && !SKIP_DIRS.test(entry.name)) await walk(entry, prefix + entry.name + '/', depth + 1, out);
        } else out.push({ path: prefix + entry.name, handle: entry });
      }
      return out;
    })();
  }

  function status(msg, live) { if (w.onStatus) w.onStatus(msg, live); }

  async function poll(force) {
    if (!w.handle || w.busy) return;
    w.busy = true;
    try {
      var list = await walk(w.handle, '', 0, []);
      var bmps = list.filter(function (f) { return /\.bmp$/i.test(f.path); });
      var archives = list.filter(function (f) { return /\.(wsz|zip)$/i.test(f.path); });
      var useArchive = !bmps.length && archives.length;
      var targets = useArchive ? archives : list;
      var metas = [];
      for (var i = 0; i < targets.length; i++) {
        var file = await targets[i].handle.getFile();
        metas.push({ path: targets[i].path, file: file });
      }
      if (useArchive) {
        metas.sort(function (a, b) { return b.file.lastModified - a.file.lastModified; });
        metas = [metas[0]];
      }
      var now = Date.now(), changed = [], sig = [];
      for (var j = 0; j < metas.length; j++) {
        var m = metas[j], key = m.file.lastModified + ':' + m.file.size;
        sig.push(m.path + '=' + key);
        if (m.file.size > MAX_SIZE) continue;
        var c = w.cache[m.path];
        if (!c || c.key !== key) {
          // a file written in the last few hundred ms may still be half-saved
          if (!force && c && now - m.file.lastModified < 250) { w.busy = false; return; }
          w.cache[m.path] = { key: key, data: new Uint8Array(await m.file.arrayBuffer()), lastModified: m.file.lastModified };
          changed.push(m.path);
        }
      }
      var sigStr = sig.join('|');
      var removed = sigStr !== w.sig && !changed.length;
      w.polls++;
      if (force || changed.length || removed) {
        w.sig = sigStr;
        Object.keys(w.cache).forEach(function (p) { if (sig.every(function (s) { return s.indexOf(p + '=') !== 0; })) delete w.cache[p]; });
        if (useArchive) {
          var a = metas[0];
          await SB.app.loadArchive(a.path, w.cache[a.path].data, { keepState: true, source: 'watch' });
        } else {
          var files = Object.keys(w.cache).map(function (p) { return { path: p, data: w.cache[p].data, lastModified: w.cache[p].lastModified }; });
          SB.app.loadFiles(files, { name: w.handle.name + '/', source: 'folder', keepState: true });
        }
        var t = new Date();
        status('watching ' + w.handle.name + '/' + (useArchive ? ' (' + metas[0].path + ')' : '') +
          (force ? '' : ' · reloaded ' + (changed.length ? changed.join(', ') : 'file list') + ' at ' + t.toLocaleTimeString()), true);
      }
    } catch (e) {
      status('watch error: ' + (e && e.message || e) + ' (stopped)', false);
      stop(true);
    }
    w.busy = false;
  }

  function start(handle) {
    stop(true);
    w.handle = handle; w.cache = {}; w.sig = ''; w.polls = 0;
    status('watching ' + handle.name + '/', true);
    poll(true);
    w.timer = setInterval(poll, INTERVAL);
    SB.bus.emit('watch', true);
  }

  function stop(silent) {
    if (w.timer) clearInterval(w.timer);
    w.timer = null;
    var had = !!w.handle;
    w.handle = null;
    if (had && !silent) status('', false);
    SB.bus.emit('watch', false);
  }

  async function pick() {
    if (!supported()) {
      status('Watching needs the File System Access API (Chrome/Edge 86+). Use Folder… to load once instead.', false);
      return;
    }
    try {
      var h = await root.showDirectoryPicker({ id: 'skinbench-watch', mode: 'read' });
      start(h);
    } catch (e) {
      if (e && e.name !== 'AbortError') status('could not open folder: ' + e.message, false);
    }
  }

  SB.watch = { supported: supported, pick: pick, start: start, stop: stop, active: function () { return !!w.handle; }, state: w };
})(typeof window !== 'undefined' ? window : globalThis);
