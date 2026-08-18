(function(){
  "use strict";

  function esc(s){ var d = document.createElement('div'); d.textContent = String(s); return d.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
  function count(n){ return Number(n).toLocaleString(); }
  function share(n){ return (Number(n) * 100).toFixed(2) + '%'; }
  function signedDelta(n){ return (n >= 0 ? '+' : '−') + Math.abs(n).toFixed(2) + 'pp'; }
  function verdictLabel(lang){
    var marks = { growing: '↑', declining: '↓', flat: '→' };
    return marks[lang.verdict] + ' ' + lang.verdict.charAt(0).toUpperCase() + lang.verdict.slice(1) + ' ' + signedDelta(lang.delta_pp);
  }
  function barWidths(lang){
    var max = Math.max(lang.recent_share, lang.prior_share, 0.0001);
    return { recent: (lang.recent_share / max * 100).toFixed(1), prior: (lang.prior_share / max * 100).toFixed(1) };
  }
  function findLanguage(name){
    return window.STACKSHIFT_MOCK.languages.filter(function(lang){ return lang.name === name; })[0] || window.STACKSHIFT_MOCK.languages[0];
  }
  function sampleBanner(){
    if (window.STACKSHIFT_LIVE) return '';
    return '<p class="error">Showing sample data — the live GitHub board couldn\'t be reached (server offline or GitHub rate-limited). These numbers are illustrative, not real.</p>';
  }
  function renderStats(lang){
    var widths = barWidths(lang);
    return '<div class="detail-heading"><h2>' + esc(lang.name) + '</h2><span class="verdict-pill verdict-large ' + esc(lang.verdict) + '">' + esc(verdictLabel(lang)) + '</span></div>' +
      '<div class="stat-grid">' +
        '<div class="stat-tile glass"><span>Recent count</span><strong>' + esc(count(lang.recent_count)) + '</strong></div>' +
        '<div class="stat-tile glass"><span>Prior count</span><strong>' + esc(count(lang.prior_count)) + '</strong></div>' +
        '<div class="stat-tile glass"><span>Recent share</span><strong>' + esc(share(lang.recent_share)) + '</strong></div>' +
        '<div class="stat-tile glass"><span>Prior share</span><strong>' + esc(share(lang.prior_share)) + '</strong></div>' +
      '</div>' +
      '<div class="bar-compare large" aria-label="Prior ' + esc(share(lang.prior_share)) + ', recent ' + esc(share(lang.recent_share)) + '">' +
        '<div class="bar-line prior"><span class="bar-label">Prior</span><div class="bar-track"><div class="bar-fill" style="width:' + esc(widths.prior) + '%"></div></div></div>' +
        '<div class="bar-line"><span class="bar-label">Recent</span><div class="bar-track"><div class="bar-fill" style="width:' + esc(widths.recent) + '%"></div></div></div>' +
      '</div>';
  }
  function deltaSentence(a, b){
    var aDelta = a.delta_pp;
    var bDelta = b.delta_pp;
    if (a.name === b.name) return a.name + ' is being compared with itself: ' + signedDelta(aDelta) + ' in both panels.';
    if (aDelta === 0 && bDelta === 0) return a.name + ' and ' + b.name + ' are both holding share steady.';
    if (aDelta > 0 && bDelta < 0) return a.name + ' is gaining share while ' + b.name + ' is losing it.';
    if (aDelta < 0 && bDelta > 0) return b.name + ' is gaining share while ' + a.name + ' is losing it.';

    var aAbs = Math.abs(aDelta);
    var bAbs = Math.abs(bDelta);
    var leader = aAbs >= bAbs ? a : b;
    var trailer = aAbs >= bAbs ? b : a;
    var larger = Math.max(aAbs, bAbs);
    var smaller = Math.min(aAbs, bAbs);
    if (smaller === 0) return leader.name + (leader.delta_pp > 0 ? ' is gaining share while ' : ' is losing share while ') + trailer.name + ' is holding steady.';
    var ratio = larger / smaller;
    if (ratio < 1.05) return a.name + ' and ' + b.name + (aDelta > 0 ? ' are gaining share at about the same pace.' : ' are losing share at about the same pace.');
    return leader.name + (leader.delta_pp > 0 ? ' is gaining share ' : ' is losing share ') + ratio.toFixed(1) + 'x faster than ' + trailer.name + '.';
  }

  var onFilterChange = function(){};

  function mount(container){
    var languages = window.STACKSHIFT_MOCK.languages;
    var options = languages.map(function(lang){ return '<option value="' + esc(lang.name) + '">' + esc(lang.name) + '</option>'; }).join('');
    container.innerHTML =
      '<div class="section-stack fade-in">' +
        sampleBanner() +
        '<header class="hero"><p class="eyebrow">Side by side</p><h1>Compare language momentum</h1><p class="hero-copy">Put two ecosystems on the same footing and compare how their creation share is moving.</p></header>' +
        '<div class="compare-pickers">' +
          '<div class="compare-picker glass"><label for="compare-a">Language A</label><select id="compare-a">' + options + '</select></div>' +
          '<div class="compare-picker glass"><label for="compare-b">Language B</label><select id="compare-b">' + options + '</select></div>' +
        '</div>' +
        '<div class="compare-panels"><div id="compare-panel-a" class="detail-card glass"></div><div id="compare-panel-b" class="detail-card glass"></div></div>' +
        '<p id="delta-line" class="delta-line glass" aria-live="polite"></p>' +
      '</div>';

    var selectA = container.querySelector('#compare-a');
    var selectB = container.querySelector('#compare-b');
    var panelA = container.querySelector('#compare-panel-a');
    var panelB = container.querySelector('#compare-panel-b');
    var deltaEl = container.querySelector('#delta-line');

    selectA.value = languages[0].name;
    selectB.value = languages[Math.min(7, languages.length - 1)].name;

    function render(){
      var a = findLanguage(selectA.value);
      var b = findLanguage(selectB.value);
      panelA.innerHTML = renderStats(a);
      panelB.innerHTML = renderStats(b);
      deltaEl.textContent = deltaSentence(a, b);
    }

    selectA.addEventListener('change', render);
    selectB.addEventListener('change', render);
    render();
    onFilterChange = function(){};
  }

  window.AppShell.registerSection('compare', { mount: mount, onFilterChange: function(newState){ onFilterChange(newState); } });
})();
