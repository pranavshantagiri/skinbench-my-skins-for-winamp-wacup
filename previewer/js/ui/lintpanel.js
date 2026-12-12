/* Lint panel. */
(function (root) {
  'use strict';
  var SB = root.SB = root.SB || {};

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function render(items, fatal) {
    var list = document.getElementById('lint-list'), badge = document.getElementById('lint-count');
    if (fatal) items = [{ level: 'error', area: 'archive', msg: fatal }];
    var n = { error: 0, warning: 0, info: 0 };
    items.forEach(function (i) { n[i.level]++; });
    badge.textContent = n.error ? n.error : n.warning ? n.warning : (items.length ? '✓' : '');
    badge.className = 'badge' + (n.error ? ' err' : n.warning ? ' warn' : '');
    var html = '<div class="lint-summary">' + n.error + ' error' + (n.error === 1 ? '' : 's') + ', ' + n.warning + ' warning' + (n.warning === 1 ? '' : 's') + ', ' + n.info + ' info</div>';
    if (!items.length) html += '<p class="muted">Nothing to report.</p>';
    items.forEach(function (it, i) {
      var bmp = it.file && bmpKey(it.file);
      html += '<div class="lint-item' + (bmp ? ' clickable' : '') + '" data-i="' + i + '"' + (bmp ? ' data-bmp="' + bmp + '"' : '') + ' title="' + (bmp ? 'Open in sprite inspector' : '') + '">' +
        '<span class="lvl ' + it.level + '">' + it.level + '</span><span><span class="area">' + esc(it.area) + '</span>' + esc(it.msg) + '</span></div>';
    });
    list.innerHTML = html;
  }

  function bmpKey(file) {
    var B = SB.sprites.bitmaps;
    for (var k in B) if (B[k].file === file) return k;
    return null;
  }

  function init() {
    document.getElementById('lint-list').addEventListener('click', function (e) {
      var el = e.target.closest('.lint-item[data-bmp]');
      if (!el) return;
      SB.inspector.select(el.dataset.bmp);
      SB.app.showTab('sprites');
    });
  }

  SB.lintPanel = { init: init, render: render };
})(typeof window !== 'undefined' ? window : globalThis);
