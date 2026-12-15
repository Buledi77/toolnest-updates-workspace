/* Re-evaluate legacy evidence at viewing time. Not a verification authority. */
(function (root) {
  'use strict';
  function day(value) {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
    var parsed = new Date(value + 'T00:00:00Z');
    return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value ? value : null;
  }
  function confidence(claims, asOf) {
    var today = day(asOf || new Date().toISOString().slice(0, 10));
    var counts = {verified_count: 0, editorial_count: 0, unknown_count: 0, conflict_count: 0};
    var seen = Object.create(null);
    (Array.isArray(claims) ? claims : []).forEach(function (claim) {
      if (!claim || typeof claim !== 'object') { counts.unknown_count++; return; }
      if (typeof claim.claim_id !== 'string' || !claim.claim_id || seen[claim.claim_id]) {
        counts.unknown_count++; return;
      }
      seen[claim.claim_id] = true;
      if (claim.status === 'disputed' || claim.status === 'official_source_conflict' || claim.scoring_state === 'CONFLICTING_SOURCES') {
        counts.conflict_count++; return;
      }
      var checked = day(claim.verified_at), expiry = day(claim.stale_after);
      if ((claim.status === 'verified' || claim.status === 'verified_official') &&
          claim.scoring_state === 'VERIFIED_MATCH' && today && checked && expiry && checked <= today && today < expiry) {
        counts.verified_count++;
      } else if (claim.status === 'editorial_assessment' && claim.scoring_state === 'EDITORIAL_ASSESSMENT') {
        counts.editorial_count++;
      } else { counts.unknown_count++; }
    });
    var level = counts.verified_count >= 3 ? 'strong' :
      (counts.verified_count >= 1 || counts.editorial_count >= 2 ? 'moderate' : 'limited');
    if (counts.conflict_count) level = level === 'strong' ? 'moderate' : 'limited';
    counts.level = level;
    counts.has_conflict = counts.conflict_count > 0;
    return counts;
  }
  root.ToolNestDecisionEvidence = {confidence: confidence};
  if (typeof module === 'object' && module.exports) module.exports = root.ToolNestDecisionEvidence;
})(typeof window !== 'undefined' ? window : globalThis);
