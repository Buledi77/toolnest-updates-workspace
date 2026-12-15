/* Isolated discovery prototype. Source rows remain separate; no verification promotion. */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var rows = [], selected = new Set(), page = 1, pageSize = 12;
  var ready = false, returnFocus = null;
  function node(tag, text, className) {
    var el = document.createElement(tag);
    if (text != null) el.textContent = String(text);
    if (className) el.className = className;
    return el;
  }
  function normalize(data) {
    var raw = Array.isArray(data) ? data : (data.tools || []).concat(data.directory_listings || []);
    if (!Array.isArray(raw)) throw new Error('Invalid catalogue shape');
    var keys = new Set(), routes = new Map();
    var result = raw.map(function (row) {
      if (!row || typeof row !== 'object') throw new Error('Invalid catalogue record');
      var slug = row.slug || row.id, key = (row.id ? 'primary:' : 'legacy:') + (row.id || row.slug);
      if (typeof slug !== 'string' || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug) || keys.has(key)) throw new Error('Invalid or duplicate source identity');
      keys.add(key); routes.set(slug, (routes.get(slug) || 0) + 1);
      var category = row.cat || (typeof row.category === 'object' && row.category ? row.category.label : row.category) || 'Not recorded';
      var trust = row.toolnestTrust || {};
      return {key: key, slug: slug, name: row.name || slug, category: String(category),
        description: String(row.shortDescription || row.summary || ''),
        label: String(trust.verificationStatus || 'Not recorded'),
        website: row.site || trust.officialSiteUrl || null};
    });
    result.forEach(function (row) { row.shared = routes.get(row.slug) > 1; });
    return result;
  }
  function safeWebsite(value) {
    try { var u = new URL(value); return u.protocol === 'https:' && !u.username && !u.password ? u.href : null; }
    catch (_) { return null; }
  }
  function fillOptions(id, field, all) {
    var control = $(id); control.replaceChildren(new Option(all, ''));
    Array.from(new Set(rows.map(function (r) { return r[field]; }))).sort(function (a,b) { return a.localeCompare(b); }).forEach(function (value) {
      control.appendChild(new Option(value, value));
    });
  }
  function restore() {
    var params = new URLSearchParams(location.search);
    $('query').value = (params.get('q') || '').slice(0, 200);
    ['category', 'label', 'sort'].forEach(function (id) {
      var value = params.get(id) || (id === 'sort' ? 'name' : '');
      var allowed = Array.from($(id).options).some(function (option) { return option.value === value; });
      $(id).value = allowed ? value : (id === 'sort' ? 'name' : '');
    });
    var requested = Number(params.get('page') || 1);
    page = Number.isSafeInteger(requested) && requested > 0 ? requested : 1;
  }
  function syncUrl() {
    var url = new URL(location.href);
    ['q','category','label','sort','page'].forEach(function (key) { url.searchParams.delete(key); });
    if ($('query').value.trim()) url.searchParams.set('q', $('query').value.trim());
    ['category','label'].forEach(function (id) { if ($(id).value) url.searchParams.set(id, $(id).value); });
    if ($('sort').value !== 'name') url.searchParams.set('sort', $('sort').value);
    if (page > 1) url.searchParams.set('page', String(page));
    history.replaceState(null, '', url.pathname + url.search + url.hash);
  }
  function saveButton(row) {
    var button = node('button', selected.has(row.key) ? '★' : '☆', 'save-button');
    button.type = 'button'; button.setAttribute('aria-label', (selected.has(row.key) ? 'Remove ' : 'Save ') + row.name + ' (' + row.key + ')');
    button.setAttribute('aria-pressed', String(selected.has(row.key)));
    button.addEventListener('click', function () {
      if (selected.has(row.key)) selected.delete(row.key); else selected.add(row.key);
      render();
      // Rendering replaces the button: restore keyboard focus to its record action.
      var buttons = $('results').querySelectorAll('.save-button');
      Array.from(buttons).find(function (b) { return b.dataset.key === row.key; })?.focus();
    });
    button.dataset.key = row.key;
    return button;
  }
  function inspect(row, trigger) {
    returnFocus = trigger;
    var content = $('dialog-content'); content.replaceChildren();
    var title = node('h2', row.name); title.id = 'dialog-title'; content.appendChild(title);
    content.appendChild(node('p', row.description || 'No description recorded.'));
    content.appendChild(node('p', 'Imported description and labels have not been independently rechecked for this preview.', 'inspector-note'));
    var list = node('dl');
    [['Source record', row.key], ['Category recorded', row.category], ['Label recorded', row.label],
      ['Route identity', row.shared ? 'Shared by multiple source rows. Identity review pending.' : 'One row in this catalogue uses this route; identity is not independently verified.']].forEach(function (pair) {
      list.append(node('dt', pair[0]), node('dd', pair[1]));
    });
    content.appendChild(list);
    var profile = node('a', 'Open existing profile ↗', 'button-dark'); profile.href = '/tools/' + row.slug + '.html'; content.appendChild(profile);
    var website = safeWebsite(row.website);
    if (website) {
      var p = node('p'), link = node('a', 'Recorded website ↗'); link.href = website; link.rel = 'noopener noreferrer';
      p.appendChild(link); content.appendChild(p);
    }
    $('record-dialog').showModal();
  }
  function render() {
    if (!ready) return;
    var query = $('query').value.trim().toLocaleLowerCase();
    var matching = rows.filter(function (row) {
      return (!$('category').value || row.category === $('category').value) && (!$('label').value || row.label === $('label').value) &&
        (!query || [row.name, row.category, row.description].join(' ').toLocaleLowerCase().includes(query));
    });
    matching.sort(function (a,b) { var order = a.name.localeCompare(b.name) || a.key.localeCompare(b.key); return $('sort').value === 'name-desc' ? -order : order; });
    var pages = Math.max(1, Math.ceil(matching.length / pageSize)); page = Math.min(page, pages);
    $('results').replaceChildren();
    matching.slice((page - 1) * pageSize, page * pageSize).forEach(function (row) {
      var tr = node('tr'), first = node('td'), cell = node('div', null, 'product-cell');
      var letter = node('span', row.name.charAt(0).toUpperCase(), 'product-letter'); letter.setAttribute('aria-hidden', 'true');
      var text = node('div'), open = node('button', row.name, 'record-open'); open.type = 'button';
      open.addEventListener('click', function () { inspect(row, open); });
      text.append(open, node('p', row.description || 'Description not recorded.', 'product-description'));
      if (row.shared) text.appendChild(node('span', 'Shared profile route · separate source row', 'shared-label'));
      cell.append(letter, text); first.appendChild(cell);
      var label = node('td'); label.appendChild(node('span', row.label, 'evidence-label'));
      var action = node('td'); action.appendChild(saveButton(row));
      tr.append(first, node('td', row.category, 'category-text'), label, action); $('results').appendChild(tr);
    });
    $('total-count').textContent = rows.length.toLocaleString('en');
    $('result-status').textContent = matching.length.toLocaleString('en') + ' of ' + rows.length.toLocaleString('en') + ' listing records';
    $('empty').hidden = matching.length > 0; $('table-wrap').hidden = matching.length === 0; $('pagination').hidden = matching.length === 0;
    $('page-status').textContent = 'Page ' + page + ' of ' + pages + ' · ' + Math.min((page-1)*pageSize+1, matching.length) + '–' + Math.min(page*pageSize, matching.length);
    $('previous').disabled = page === 1; $('next').disabled = page === pages;
    $('saved-count').textContent = String(selected.size); syncUrl();
  }
  function reset() { $('query').value = ''; $('category').value = ''; $('label').value = ''; $('sort').value = 'name'; page = 1; render(); }
  function renderShortlist() {
    var content = $('shortlist-content'); content.replaceChildren();
    if (!selected.size) content.appendChild(node('p', 'Nothing saved yet. Use the star beside a listing to start a shortlist.'));
    rows.filter(function (row) { return selected.has(row.key); }).forEach(function (row) {
      var item = node('div', null, 'shortlist-item'), text = node('div'), link = node('a', row.name);
      link.href = '/tools/' + row.slug + '.html'; text.append(link, node('small', row.key));
      var remove = node('button', 'Remove'); remove.type = 'button'; remove.setAttribute('aria-label', 'Remove ' + row.name + ' (' + row.key + ')');
      remove.addEventListener('click', function () { selected.delete(row.key); render(); renderShortlist(); $('close-shortlist').focus(); });
      item.append(text, remove); content.appendChild(item);
    });
  }
  async function load() {
    ready = false; $('error').hidden = true; $('result-status').textContent = 'Loading catalogue…';
    try {
      var response = await fetch('/data/tools-v1.json');
      if (!response.ok) throw new Error('Catalogue unavailable');
      rows = normalize(await response.json());
      fillOptions('category', 'category', 'All categories'); fillOptions('label', 'label', 'All recorded labels');
      restore(); ready = true; render();
    } catch (_) {
      $('error').hidden = false; $('table-wrap').hidden = true; $('pagination').hidden = true; $('empty').hidden = true;
      $('result-status').textContent = 'Catalogue unavailable';
    }
  }
  $('search-form').addEventListener('submit', function (event) { event.preventDefault(); page=1; render(); });
  $('query').maxLength = 200;
  $('query').addEventListener('input', function () { page=1; render(); });
  ['category','label','sort'].forEach(function (id) { $(id).addEventListener('change', function () { page=1; render(); }); });
  $('reset').addEventListener('click', reset); $('empty-reset').addEventListener('click', reset);
  $('previous').addEventListener('click', function () { page--; render(); }); $('next').addEventListener('click', function () { page++; render(); });
  $('retry').addEventListener('click', load);
  $('close-dialog').addEventListener('click', function () { $('record-dialog').close(); });
  $('record-dialog').addEventListener('close', function () { if (returnFocus && returnFocus.isConnected) returnFocus.focus(); });
  $('open-shortlist').addEventListener('click', function () { renderShortlist(); $('shortlist-dialog').showModal(); });
  $('close-shortlist').addEventListener('click', function () { $('shortlist-dialog').close(); });
  window.addEventListener('popstate', function () { if (ready) { restore(); render(); } });
  load();
})();
