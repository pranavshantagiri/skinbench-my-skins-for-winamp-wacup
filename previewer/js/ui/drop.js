/* Drag & drop, paste and the file inputs. Accepts a .wsz/.zip, loose skin
   files, a folder (recursively, via webkitGetAsEntry), or an audio file. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};
  var AUDIO = /\.(mp3|ogg|oga|wav|flac|m4a|aac|opus|webm|mp2)$/i;
  var ARCHIVE = /\.(wsz|zip)$/i;

  function readFile(f) {
    return f.arrayBuffer().then(function (ab) { return new Uint8Array(ab); });
  }

  // [{path, file}] -> load as loose files
  function loadLoose(list, name) {
    return Promise.all(list.map(function (it) {
      return readFile(it.file).then(function (d) { return { path: it.path, data: d, lastModified: it.file.lastModified }; });
    })).then(function (files) {
      // a folder that only contains an archive: load the archive
      var hasBmp = files.some(function (f) { return /\.bmp$/i.test(f.path); });
      var arc = files.filter(function (f) { return ARCHIVE.test(f.path); });
      if (!hasBmp && arc.length) return SB.app.loadArchive(arc[0].path, arc[0].data);
      return SB.app.loadFiles(files, { name: name, source: 'folder' });
    });
  }

  function handleFiles(files) {
    files = Array.prototype.slice.call(files || []);
    if (!files.length) return;
    var audio = files.filter(function (f) { return AUDIO.test(f.name) || /^audio\//.test(f.type); });
    var rest = files.filter(function (f) { return audio.indexOf(f) < 0; });
    if (audio.length) SB.audio.load(audio[0]);
    if (!rest.length) return;
    var arc = rest.filter(function (f) { return ARCHIVE.test(f.name); });
    if (arc.length || rest.length === 1) {
      var f = arc[0] || rest[0];
      return readFile(f).then(function (d) { return SB.app.loadArchive(f.name, d); });
    }
    return loadLoose(rest.map(function (f) { return { path: f.name, file: f }; }), 'loose files');
  }

  function entryFiles(entry, prefix) {
    return new Promise(function (resolve) {
      if (entry.isFile) {
        entry.file(function (f) { resolve([{ path: prefix + entry.name, file: f }]); }, function () { resolve([]); });
        return;
      }
      var reader = entry.createReader(), all = [];
      var next = function () {
        reader.readEntries(function (batch) {
          if (!batch.length) {
            Promise.all(all.map(function (e) { return entryFiles(e, prefix + entry.name + '/'); }))
              .then(function (lists) { resolve([].concat.apply([], lists)); });
            return;
          }
          all = all.concat(batch);
          next();
        }, function () { resolve([]); });
      };
      next();
    });
  }

  function onDrop(e) {
    e.preventDefault();
    document.body.classList.remove('dragging');
    var dt = e.dataTransfer;
    var items = dt.items ? Array.prototype.slice.call(dt.items).filter(function (it) { return it.kind === 'file'; }) : [];
    // Must be grabbed synchronously inside the event.
    var entries = items.map(function (it) { return it.webkitGetAsEntry ? it.webkitGetAsEntry() : null; });
    var handles = items.map(function (it) { return it.getAsFileSystemHandle ? it.getAsFileSystemHandle() : null; });
    var files = dt.files;
    var dirIdx = entries.findIndex(function (en) { return en && en.isDirectory; });
    if (dirIdx < 0) return handleFiles(files);
    var dirEntry = entries[dirIdx];
    // Chrome hands out a real directory handle: watch it.
    var hp = handles[dirIdx];
    (hp ? hp.catch(function () { return null; }) : Promise.resolve(null)).then(function (h) {
      if (h && h.kind === 'directory') { SB.watch.start(h); return; }
      return entryFiles(dirEntry, '').then(function (list) {
        list = list.map(function (it) { return { path: it.path.slice(dirEntry.name.length + 1), file: it.file }; });
        return loadLoose(list, dirEntry.name + '/');
      });
    }).catch(function (err) { SB.app.error(err); });
  }

  function init() {
    var depth = 0;
    document.addEventListener('dragenter', function (e) {
      if (!e.dataTransfer || Array.prototype.indexOf.call(e.dataTransfer.types, 'Files') < 0) return;
      depth++; document.body.classList.add('dragging');
    });
    document.addEventListener('dragleave', function () { if (--depth <= 0) { depth = 0; document.body.classList.remove('dragging'); } });
    document.addEventListener('dragover', function (e) { e.preventDefault(); });
    document.addEventListener('drop', function (e) { depth = 0; onDrop(e); });
    document.addEventListener('paste', function (e) {
      var f = e.clipboardData && e.clipboardData.files;
      if (f && f.length) { e.preventDefault(); handleFiles(f); }
    });
    var skinIn = document.getElementById('file-skin');
    var dirIn = document.getElementById('file-folder');
    var audIn = document.getElementById('file-audio');
    skinIn.addEventListener('change', function () { handleFiles(skinIn.files); skinIn.value = ''; });
    audIn.addEventListener('change', function () { if (audIn.files[0]) SB.audio.load(audIn.files[0]); audIn.value = ''; });
    dirIn.addEventListener('change', function () {
      var list = Array.prototype.map.call(dirIn.files, function (f) {
        var rel = f.webkitRelativePath || f.name;
        return { path: rel.indexOf('/') >= 0 ? rel.slice(rel.indexOf('/') + 1) : rel, file: f };
      });
      var top = dirIn.files[0] && (dirIn.files[0].webkitRelativePath || '').split('/')[0];
      if (list.length) loadLoose(list, (top || 'folder') + '/');
      dirIn.value = '';
    });
    SB.bus.on('ui:open', function () { skinIn.click(); });
    SB.bus.on('ui:openAudio', function () { audIn.click(); });
  }

  SB.drop = { init: init, handleFiles: handleFiles };
})(typeof window !== 'undefined' ? window : globalThis);
