/* Progressive enhancement: select an existing editorial guide, never invent one. */
(function () {
  'use strict';
  var root = document.getElementById('comparison-picker');
  if (!root) return;
  var guides = [];
  document.querySelectorAll('.comparison-card').forEach(function (card) {
    var names = card.querySelectorAll('.cc-name');
    var href = card.getAttribute('href');
    if (names.length !== 2 || !/^\/compare\/[a-z0-9-]+\.html$/.test(href)) return;
    guides.push({a: names[0].textContent.trim(), b: names[1].textContent.trim(), href: href});
  });
  if (!guides.length) return;
  var first = document.getElementById('compare-first');
  var second = document.getElementById('compare-second');
  var link = document.getElementById('compare-open');
  var status = document.getElementById('compare-picker-status');
  function option(value, text) {
    var item = document.createElement('option');
    item.value = value;
    item.textContent = text;
    return item;
  }
  var names = Array.from(new Set(guides.flatMap(function (guide) { return [guide.a, guide.b]; }))).sort(function (a, b) { return a.localeCompare(b); });
  names.forEach(function (name) { first.appendChild(option(name, name)); });
  function updateLink() {
    var match = guides.find(function (guide) {
      return (guide.a === first.value && guide.b === second.value) || (guide.b === first.value && guide.a === second.value);
    });
    link.hidden = !match;
    if (match) {
      link.setAttribute('href', match.href);
      link.textContent = 'Read ' + first.value + ' vs ' + second.value + ' →';
      status.textContent = 'Guide available. Check the source dates and current vendor plans before buying.';
    } else {
      link.removeAttribute('href');
      status.textContent = first.value ? 'Choose a second tool to open its comparison.' : 'Choose a tool to see the comparisons we have published.';
    }
  }
  first.addEventListener('change', function () {
    second.replaceChildren(option('', 'Choose an alternative'));
    var partners = guides.filter(function (guide) { return guide.a === first.value || guide.b === first.value; }).map(function (guide) { return guide.a === first.value ? guide.b : guide.a; });
    Array.from(new Set(partners)).sort(function (a, b) { return a.localeCompare(b); }).forEach(function (name) { second.appendChild(option(name, name)); });
    second.disabled = !first.value;
    updateLink();
  });
  second.addEventListener('change', updateLink);
  root.hidden = false;
  updateLink();
})();
