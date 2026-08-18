(function(root, factory){
  if (typeof module === 'object' && module.exports){ module.exports = factory(); }
  else { root.STACKSHIFT_MOCK = factory(); }
})(typeof self !== 'undefined' ? self : this, function(){
  return {
    fetched_at: "2026-08-18T12:00:00Z",
    windows: {
      recent: { start: "2026-02-18", end: "2026-08-18" },
      prior: { start: "2025-08-20", end: "2026-02-17" }
    },
    languages: [
      { name: "Rust", recent_count: 41200, prior_count: 35100, recent_share: 0.0231, prior_share: 0.0198, delta_pp: 0.33, pct_change: 0.167, verdict: "growing" },
      { name: "TypeScript", recent_count: 198400, prior_count: 176300, recent_share: 0.1112, prior_share: 0.0995, delta_pp: 1.17, pct_change: 0.118, verdict: "growing" },
      { name: "Python", recent_count: 312600, prior_count: 289100, recent_share: 0.1752, prior_share: 0.1631, delta_pp: 1.21, pct_change: 0.074, verdict: "growing" },
      { name: "Go", recent_count: 58900, prior_count: 56200, recent_share: 0.0330, prior_share: 0.0317, delta_pp: 0.13, pct_change: 0.041, verdict: "flat" },
      { name: "PHP", recent_count: 21300, prior_count: 24800, recent_share: 0.0119, prior_share: 0.0140, delta_pp: -0.21, pct_change: -0.15, verdict: "declining" },
      { name: "Ruby", recent_count: 9800, prior_count: 12100, recent_share: 0.0055, prior_share: 0.0068, delta_pp: -0.13, pct_change: -0.191, verdict: "declining" },
      { name: "Java", recent_count: 87200, prior_count: 91400, recent_share: 0.0489, prior_share: 0.0517, delta_pp: -0.28, pct_change: -0.054, verdict: "declining" },
      { name: "Swift", recent_count: 14600, prior_count: 12900, recent_share: 0.0082, prior_share: 0.0073, delta_pp: 0.09, pct_change: 0.123, verdict: "growing" },
      { name: "JavaScript", recent_count: 281500, prior_count: 295000, recent_share: 0.1577, prior_share: 0.1664, delta_pp: -0.87, pct_change: -0.052, verdict: "declining" },
      { name: "C#", recent_count: 76300, prior_count: 78100, recent_share: 0.0428, prior_share: 0.0441, delta_pp: -0.13, pct_change: -0.024, verdict: "flat" },
      { name: "Kotlin", recent_count: 20700, prior_count: 18100, recent_share: 0.0116, prior_share: 0.0102, delta_pp: 0.14, pct_change: 0.137, verdict: "growing" },
      { name: "C++", recent_count: 68200, prior_count: 70100, recent_share: 0.0382, prior_share: 0.0396, delta_pp: -0.14, pct_change: -0.036, verdict: "flat" },
      { name: "Dart", recent_count: 16500, prior_count: 13900, recent_share: 0.0092, prior_share: 0.0078, delta_pp: 0.14, pct_change: 0.179, verdict: "growing" },
      { name: "Elixir", recent_count: 6200, prior_count: 5900, recent_share: 0.0035, prior_share: 0.0033, delta_pp: 0.02, pct_change: 0.061, verdict: "growing" },
      { name: "C", recent_count: 44700, prior_count: 46200, recent_share: 0.0250, prior_share: 0.0261, delta_pp: -0.11, pct_change: -0.032, verdict: "flat" }
    ]
  };
});
