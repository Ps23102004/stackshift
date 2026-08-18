(function(){
  "use strict";

  function esc(s){ var d = document.createElement('div'); d.textContent = String(s); return d.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
  function count(n){ return Number(n).toLocaleString(); }
  function share(n){ return (Number(n) * 100).toFixed(2) + '%'; }
  function signedDelta(n){ return (n >= 0 ? '+' : '−') + Math.abs(n).toFixed(2) + 'pp'; }
  function verdictLabel(lang){
    var marks = { growing: '↑', declining: '↓', flat: '→' };
    var label = lang.verdict.charAt(0).toUpperCase() + lang.verdict.slice(1);
    return marks[lang.verdict] + ' ' + label + ' ' + signedDelta(lang.delta_pp);
  }
  function barWidths(lang){
    var max = Math.max(lang.recent_share, lang.prior_share, 0.0001);
    return { recent: (lang.recent_share / max * 100).toFixed(1), prior: (lang.prior_share / max * 100).toFixed(1) };
  }
  function sampleBanner(){
    if (window.STACKSHIFT_LIVE) return '';
    return '<p class="error">Showing sample data — the live GitHub board couldn\'t be reached (server offline or GitHub rate-limited). These numbers are illustrative, not real.</p>';
  }

  var onFilterChange = function(){};

  function mount(container){
    var data = window.STACKSHIFT_MOCK;
    container.innerHTML =
      '<div class="section-stack fade-in">' +
        sampleBanner() +
        '<header class="hero">' +
          '<p class="eyebrow">Repository momentum</p>' +
          '<h1>Growing vs declining, from real GitHub data</h1>' +
          '<p class="hero-copy">A directional view of which programming languages are gaining or losing share among newly created repositories.</p>' +
        '</header>' +
        '<div class="window-strip glass" aria-label="Comparison windows">' +
          '<div><span class="window-label">Recent window</span><span class="window-value">' + esc(data.windows.recent.start) + ' → ' + esc(data.windows.recent.end) + '</span></div>' +
          '<div><span class="window-label">Prior window</span><span class="window-value">' + esc(data.windows.prior.start) + ' → ' + esc(data.windows.prior.end) + '</span></div>' +
          '<div class="window-fetched"><span class="window-label">Snapshot</span><span class="window-value">' + esc(new Date(data.fetched_at).toLocaleString()) + '</span></div>' +
        '</div>' +
        '<div class="board-toolbar">' +
          '<h2>Language board</h2>' +
          '<label class="sort-control" for="board-sort"><span>Sort by</span><select id="board-sort"><option value="delta">Δ share</option><option value="volume">Volume</option></select></label>' +
        '</div>' +
        '<ul id="language-list" class="language-list stagger"></ul>' +
        '<details class="methodology glass">' +
          '<summary>Methodology &amp; honest caveats</summary>' +
          '<div class="methodology-body"><ul>' +
            '<li><strong>total_count</strong> is a GitHub Search API approximation, not a complete census.</li>' +
            '<li>Language is Linguist\'s primary-language guess for each repository.</li>' +
            '<li>New-repository creation share is not the same thing as production usage.</li>' +
          '</ul></div>' +
        '</details>' +
      '</div>';

    var listEl = container.querySelector('#language-list');
    var sortEl = container.querySelector('#board-sort');

    function render(){
      var languages = data.languages.slice();
      if (sortEl.value === 'volume') languages.sort(function(a, b){ return b.recent_count - a.recent_count; });
      else languages.sort(function(a, b){ return b.delta_pp - a.delta_pp; });

      listEl.innerHTML = languages.map(function(lang){
        var widths = barWidths(lang);
        return '<li class="language-row glass">' +
          '<div class="language-title"><span class="language-name">' + esc(lang.name) + '</span><span class="verdict-pill ' + esc(lang.verdict) + '">' + esc(verdictLabel(lang)) + '</span></div>' +
          '<div class="row-stats">' +
            '<div class="row-stat"><strong>' + esc(count(lang.recent_count)) + '</strong><span>recent repos</span></div>' +
            '<div class="row-stat"><strong>' + esc(share(lang.recent_share)) + '</strong><span>recent share</span></div>' +
          '</div>' +
          '<div class="bar-compare" aria-label="Prior ' + esc(share(lang.prior_share)) + ', recent ' + esc(share(lang.recent_share)) + '">' +
            '<div class="bar-line prior"><span class="bar-label">Prior</span><div class="bar-track"><div class="bar-fill" style="width:' + esc(widths.prior) + '%"></div></div></div>' +
            '<div class="bar-line"><span class="bar-label">Recent</span><div class="bar-track"><div class="bar-fill" style="width:' + esc(widths.recent) + '%"></div></div></div>' +
          '</div>' +
        '</li>';
      }).join('');
    }

    sortEl.addEventListener('change', render);
    render();
    onFilterChange = function(){};
  }

  window.AppShell.registerSection('board', { mount: mount, onFilterChange: function(newState){ onFilterChange(newState); } });
})();
