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

  var onFilterChange = function(){};

  function mount(container, appState){
    var languages = window.STACKSHIFT_MOCK.languages;
    var initialName = appState.get().language || languages[0].name;
    container.innerHTML =
      '<div class="section-stack fade-in">' +
        sampleBanner() +
        '<header class="hero"><p class="eyebrow">Language detail</p><h1>One ecosystem, two windows</h1><p class="hero-copy">Inspect repository volume and share movement for a single language.</p></header>' +
        '<div class="picker-card glass"><label for="language-picker">Choose a language</label><select id="language-picker">' +
          languages.map(function(lang){ return '<option value="' + esc(lang.name) + '">' + esc(lang.name) + '</option>'; }).join('') +
        '</select></div>' +
        '<div id="language-detail" class="detail-card glass"></div>' +
        '<aside class="caveat-card glass"><h3>Read this as a directional signal</h3><ul>' +
          '<li><strong>total_count</strong> is a GitHub Search API approximation.</li>' +
          '<li>Language is Linguist\'s primary-language guess.</li>' +
          '<li>New-repository creation share is not production usage.</li>' +
        '</ul></aside>' +
      '</div>';

    var selectEl = container.querySelector('#language-picker');
    var detailEl = container.querySelector('#language-detail');

    function render(name){
      var lang = findLanguage(name);
      selectEl.value = lang.name;
      detailEl.innerHTML = renderStats(lang);
    }

    selectEl.addEventListener('change', function(){
      render(selectEl.value);
      appState.set({ language: selectEl.value });
    });

    render(initialName);
    onFilterChange = function(newState){
      if (newState.language && newState.language !== selectEl.value) render(newState.language);
    };
  }

  window.AppShell.registerSection('language', { mount: mount, onFilterChange: function(newState){ onFilterChange(newState); } });
})();
