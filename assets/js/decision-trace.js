/* Explain recorded catalogue scoring separately from legacy evidence quality. */
(function (root) {
  'use strict';
  function escape(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c];
    });
  }
  function render(trace, evidence) {
    var rows = (Array.isArray(trace) ? trace : []).map(function (entry) {
      entry = entry || {};
      var label = {RECORDED_MATCH: 'Recorded match', RECORDED_MISMATCH: 'Recorded mismatch', UNKNOWN: 'Unknown / skipped'}[entry.state] || 'Unknown / skipped';
      return '<tr><td>' + escape(entry.rule) + '</td><td>' + escape(entry.field) + '</td><td>' + label +
        '</td><td>' + escape(entry.points) + ' / ' + escape(entry.max) + '</td></tr>';
    }).join('');
    var summary = evidence || {};
    function count(key) { var n = summary[key]; return Number.isInteger(n) && n >= 0 ? n : 0; }
    return '<details class="de-details de-calculation"><summary class="de-details-summary">How this result was calculated</summary>' +
      '<div class="de-details-content"><p>Fit points use recorded catalogue fields, not independent verification. Unknown dimensions earn zero points; scores are not probabilities or measured product quality.</p>' +
      '<div style="overflow-x:auto" tabindex="0" role="region" aria-label="Recorded fit calculation"><table><caption>Fit calculation by selected criterion</caption>' +
      '<thead><tr><th scope="col">Rule</th><th scope="col">Recorded field</th><th scope="col">Result</th><th scope="col">Points / maximum</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
      '<p class="de-evidence-counts">Legacy verified claims: ' + count('verified_count') + '; editorial assessments: ' + count('editorial_count') +
      '; unknown/ineligible claims: ' + count('unknown_count') + '; conflicting claims: ' + count('conflict_count') +
      '.</p><p>Evidence counts are separate from fit points. They do not establish that every matching field was verified, and do not represent hands-on testing.</p></div></details>';
  }
  root.ToolNestDecisionTrace = {render: render};
  if (typeof module === 'object' && module.exports) module.exports = root.ToolNestDecisionTrace;
})(typeof window !== 'undefined' ? window : globalThis);
