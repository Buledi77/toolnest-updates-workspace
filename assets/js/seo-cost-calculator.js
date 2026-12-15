/* Source-backed estimates only; unknown, stale or disputed pricing is not a quote. */
(function () {
  'use strict';
  var island = document.getElementById('ledger-data');
  var sites = document.getElementById('sites');
  var keywords = document.getElementById('keywords');
  var billing = document.getElementById('billing');
  var output = document.getElementById('result');
  if (!island || !sites || !keywords || !billing || !output) return;
  var data;
  try { data = JSON.parse(island.textContent); }
  catch (_) { output.textContent = 'Pricing evidence could not be loaded. No estimate is available.'; return; }
  function numeric(value) { return typeof value === 'number' && Number.isFinite(value) && value >= 0 ? value : null; }
  function eligible(entry) {
    var today = new Date().toISOString().slice(0, 10);
    return ['verified', 'verified_official', 'verified_official_dynamic'].indexOf(entry.status) !== -1 &&
      /^\d{4}-\d{2}-\d{2}$/.test(entry.verified_at || '') &&
      /^\d{4}-\d{2}-\d{2}$/.test(entry.stale_after || '') &&
      entry.verified_at <= today && today < entry.stale_after;
  }
  function calculate() {
    var count = Math.max(1, parseInt(sites.value, 10) || 1);
    var tracked = Math.max(1, parseInt(keywords.value, 10) || 1);
    var annual = billing.value === 'annual';
    var names = {semrush: 'Semrush', 'moz-pro': 'Moz Pro', ahrefs: 'Ahrefs'};
    var rows = Object.keys(data).map(function (id) {
      var entry = data[id], name = names[id] || id;
      if (!eligible(entry)) return name + ': pricing needs source review; no estimate available';
      var fits = (entry.plans || []).filter(function (plan) {
        var capacity = numeric(plan.websites !== undefined ? plan.websites : plan.tracked_sites);
        var limit = numeric(plan.daily_tracked_keywords !== undefined ? plan.daily_tracked_keywords : plan.tracked_keywords);
        var price = numeric(annual ? plan.annual_monthly_equivalent_usd :
          (plan.monthly_usd !== undefined ? plan.monthly_usd : plan.displayed_monthly_usd));
        return capacity !== null && limit !== null && price !== null && count <= capacity && tracked <= limit;
      });
      function amount(plan) { return annual ? plan.annual_monthly_equivalent_usd : (plan.monthly_usd !== undefined ? plan.monthly_usd : plan.displayed_monthly_usd); }
      fits.sort(function (a, b) { return amount(a) - amount(b); });
      return name + ': ' + (fits.length ? fits[0].name + ' at $' + amount(fits[0]) + '/mo' +
        (annual ? ' (annual billing equivalent)' : ' (monthly billing)') : 'no source-checked plan fits the supplied constraints');
    });
    output.textContent = rows.join(' | ');
  }
  [sites, keywords, billing].forEach(function (input) {
    input.addEventListener('input', calculate);
    input.addEventListener('change', calculate);
  });
  calculate();
})();
