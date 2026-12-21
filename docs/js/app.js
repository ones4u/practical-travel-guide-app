/* Practical Travel Guide — offline app logic (vanilla JS, no network calls) */
(function () {
  'use strict';

  // ------------------------------------------------------------------ //
  // Native bridge (Android WebView exposes window.Android;
  // the GitHub Pages web test edition falls back to window.PTGBridge)
  // ------------------------------------------------------------------ //
  function bridge() { return window.Android || window.PTGBridge || null; }
  var Native = {
    call: function (name) {
      try {
        var b = bridge();
        if (b && typeof b[name] === 'function') {
          return b[name].apply(b, Array.prototype.slice.call(arguments, 1));
        }
      } catch (e) { /* ignore bridge errors */ }
      return null;
    },
    has: function (name) {
      var b = bridge();
      return !!(b && typeof b[name] === 'function');
    }
  };

  // ------------------------------------------------------------------ //
  // i18n
  // ------------------------------------------------------------------ //
  var I18N = {
    en: {
      subtitle: 'Offline guides & travel tools',
      langBtn: '한',
      tabs: { guides: 'Guides', tools: 'Tools', essentials: 'Essentials', checklist: 'Checklist', saved: 'Saved' },
      guideCount: '{n} guides',
      checked: 'Checked {date}',
      cheatSheet: 'Fare & rule cheat-sheet',
      guidesTitle: 'Guides',
      guideWord: 'Guide',
      readMin: '{n} min read',
      save: 'Save',
      savedLabel: 'Saved',
      removedLabel: 'Removed',
      back: 'Back',
      share: 'Share',
      checkedOn: 'Checked {date}',
      koNote: 'The full guide is in English. Korean summary below.',
      related: 'More in {country}',
      footnote: 'Information checked on {date}. Fares and rules change — confirm on the official page before you travel.',
      shareSuffix: 'Practical Travel Guide — offline travel app',
      converter: 'Currency converter',
      amount: 'Amount',
      from: 'From',
      to: 'To',
      swap: 'Swap currencies',
      rateLine: '1 {from} = {rate} {to} · reference rate, editable',
      rateNote: 'Offline reference rates as of 2026-12-21 (mid-market). Cards and cash add a margin — edit to your own rate.',
      editRates: 'Edit rates',
      resetRates: 'Reset to reference',
      saveRates: 'Save',
      close: 'Close',
      ratesTitle: 'Reference rates (KRW per 1 unit)',
      ratesDesc: 'Stored on this device only.',
      quickPairs: 'Quick pairs',
      duty: 'Duty-free & tax refund',
      price: 'Price paid (tax included)',
      taxIncluded: 'Tax included',
      netPrice: 'Price excluding tax',
      inKrw: 'In Korean won',
      minimum: 'Minimum spend',
      eligible: 'Eligible range',
      belowMin: 'Below the minimum spend',
      dutyNote: 'Estimate only — the actual refund is the tax minus the operator fee.',
      emergency: 'Emergency numbers',
      tapDial: 'Tap a number to open the dialer',
      tapCopy: 'Tap a phrase to copy it',
      phrases: 'Phrase cards',
      catAll: 'All', catBasic: 'Basics', catShopping: 'Shopping & paying', catTransport: 'Getting around', catEmergency: 'Emergency', catRail: 'Rail',
      progress: '{done} of {total} done',
      resetChecklist: 'Reset checklist',
      confirmReset: 'Tap again to reset',
      checklistReset: 'Checklist reset',
      allFilter: 'All',
      savedGuides: 'Saved guides',
      noSaved: 'No saved guides yet. Tap the bookmark on any guide to keep it here.',
      settings: 'App & privacy',
      language: 'Language',
      adPrivacy: 'Ad privacy settings (GDPR)',
      adPrivacySub: 'Change your consent choices',
      privacy: 'Privacy policy',
      contact: 'Contact',
      about: 'About this app',
      aboutText: '{guides} offline field guides for Korea, Japan, Thailand and Europe Rail, plus an offline currency and tax-refund calculator, checklist, emergency numbers and phrase cards. Works without a data connection.',
      offlineNote: 'All guides are stored inside the app. No account, no tracking.',
      version: 'Version {v}',
      copied: 'Copied',
      linkOpened: 'Opening link…',
      ratesSaved: 'Rates saved',
      ratesReset: 'Reference rates restored',
      loadError: 'Could not load the offline content.',
      info: 'Info'
    },
    ko: {
      subtitle: '오프라인 가이드 & 여행 도구',
      langBtn: 'EN',
      tabs: { guides: '가이드', tools: '계산기', essentials: '필수정보', checklist: '체크리스트', saved: '저장' },
      guideCount: '가이드 {n}편',
      checked: '{date} 확인',
      cheatSheet: '요금·규정 한눈에',
      guidesTitle: '가이드',
      guideWord: '가이드',
      readMin: '{n}분 읽기',
      save: '저장',
      savedLabel: '저장됨',
      removedLabel: '저장 해제',
      back: '뒤로',
      share: '공유',
      checkedOn: '{date} 확인',
      koNote: '본문은 원문(영어)으로 제공됩니다. 아래는 한국어 요약입니다.',
      related: '{country}의 다른 가이드',
      footnote: '{date} 기준으로 확인한 정보입니다. 요금·규정은 바뀔 수 있으니 출국 전 공식 페이지에서 확인하세요.',
      shareSuffix: 'Practical Travel Guide — 오프라인 여행 앱',
      converter: '환율 계산기',
      amount: '금액',
      from: '보내는 통화',
      to: '받는 통화',
      swap: '통화 바꾸기',
      rateLine: '1 {from} = {rate} {to} · 참고 환율 (수정 가능)',
      rateNote: '2026-12-21 기준 오프라인 참고 환율(시장 중간가)입니다. 카드·현금 환율에는 수수료가 붙으니 본인 환율로 수정하세요.',
      editRates: '환율 수정',
      resetRates: '기본값으로',
      saveRates: '저장',
      close: '닫기',
      ratesTitle: '참고 환율 (1단위당 원)',
      ratesDesc: '이 기기에만 저장됩니다.',
      quickPairs: '빠른 변환',
      duty: '면세·부가세 환급 계산기',
      price: '결제 금액 (세금 포함)',
      taxIncluded: '포함된 세금',
      netPrice: '세전 가격',
      inKrw: '원화 환산',
      minimum: '최소 구매 금액',
      eligible: '환급 가능 금액대',
      belowMin: '최소 금액 미달',
      dutyNote: '참고용 추정치이며 실제 환급액은 환급대행 수수료에 따라 달라집니다.',
      emergency: '긴급 연락처',
      tapDial: '번호를 누르면 전화 앱이 열립니다',
      tapCopy: '회화를 누르면 복사됩니다',
      phrases: '필수 회화 카드',
      catAll: '전체', catBasic: '기본', catShopping: '쇼핑·결제', catTransport: '교통', catEmergency: '긴급', catRail: '철도',
      progress: '{total}개 중 {done}개 완료',
      resetChecklist: '체크리스트 초기화',
      confirmReset: '한 번 더 누르면 초기화됩니다',
      checklistReset: '체크리스트를 초기화했습니다',
      allFilter: '전체',
      savedGuides: '저장한 가이드',
      noSaved: '저장한 가이드가 없습니다. 가이드의 북마크를 누르면 여기에 모입니다.',
      settings: '앱·개인정보',
      language: '언어',
      adPrivacy: '광고 개인정보 설정 (GDPR)',
      adPrivacySub: '동의 항목 다시 선택',
      privacy: '개인정보처리방침',
      contact: '문의하기',
      about: '앱 정보',
      aboutText: '한국·일본·태국·유럽 철도 오프라인 가이드 {guides}편과 오프라인 환율·면세 계산기, 체크리스트, 긴급 연락처, 회화 카드를 담았습니다. 데이터 연결 없이도 작동합니다.',
      offlineNote: '모든 가이드는 앱 안에 저장되어 있습니다. 계정도, 추적도 없습니다.',
      version: '버전 {v}',
      copied: '복사됨',
      linkOpened: '링크를 엽니다…',
      ratesSaved: '환율이 저장되었습니다',
      ratesReset: '기본 환율로 되돌렸습니다',
      loadError: '오프라인 콘텐츠를 불러올 수 없습니다.',
      info: '정보'
    }
  };

  // ------------------------------------------------------------------ //
  // Icons
  // ------------------------------------------------------------------ //
  var ICON = {
    guides: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6.6C10.4 5.2 8.2 4.5 5.5 4.5H4v13h2c2.4 0 4.4.7 6 2 1.6-1.3 3.6-2 6-2h2v-13h-1.5c-2.7 0-4.9.7-6.5 2.1z"/><path d="M12 6.6v12.9"/></svg>',
    tools: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="3.2" width="14" height="17.6" rx="2.6"/><path d="M8.2 7.6h7.6"/><path d="M8.6 11.6h.01M12 11.6h.01M15.4 11.6h.01M8.6 15h.01M12 15h.01M15.4 15h.01M8.6 18.2h.01M12 18.2h.01M15.4 18.2h.01"/></svg>',
    essentials: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.6l8.6 15.4H3.4L12 3.6z"/><path d="M12 9.6v4.6M12 17h.01"/></svg>',
    checklist: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="3.2"/><path d="M8 9.6l2 2 4-4.4M8 15.6h8"/></svg>',
    saved: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M6.6 4h10.8v16L12 16.2 6.6 20V4z"/></svg>',
    bookmark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6.6 4h10.8v16L12 16.2 6.6 20V4z"/></svg>',
    back: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>',
    share: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V4M8.5 7.5L12 4l3.5 3.5M5.5 13v5.5A1.5 1.5 0 007 20h10a1.5 1.5 0 001.5-1.5V13"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.6l4.5 4.4L19 7.4"/></svg>',
    swap: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 7h11l-3.2-3.2M17 17H6l3.2 3.2"/></svg>'
  };

  // ------------------------------------------------------------------ //
  // State
  // ------------------------------------------------------------------ //
  var LS = {
    lang: 'ptg_lang',
    bookmarks: 'ptg_bookmarks_v1',
    checks: 'ptg_checks_v1',
    rates: 'ptg_rates_v1',
    prefs: 'ptg_prefs_v1'
  };

  function readJSON(key, fallback) {
    try {
      var raw = localStorage.getItem(key);
      if (!raw) return fallback;
      return JSON.parse(raw);
    } catch (e) { return fallback; }
  }
  function writeJSON(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* storage full */ }
  }

  var state = {
    data: null,
    lang: 'en',
    tab: 'guides',
    country: 'korea',
    article: null,
    articleCache: {},
    bookmarks: [],
    checks: {},
    rates: {},          // overrides: code -> KRW per 1 unit
    prefs: { from: 'USD', to: 'KRW', amount: '100', dutyCountry: 'korea', dutyPrice: '', phraseLang: 'korea', phraseCat: 'all', checkFilter: 'all' },
    resetArmed: 0,
    mainScroll: 0,
    articleScrollTop: 0
  };

  function loadState() {
    try {
      state.lang = localStorage.getItem(LS.lang) || (navigator.language && navigator.language.indexOf('ko') === 0 ? 'ko' : 'en');
    } catch (e) { state.lang = 'en'; }
    if (state.lang !== 'ko' && state.lang !== 'en') state.lang = 'en';
    state.bookmarks = readJSON(LS.bookmarks, []);
    if (!Array.isArray(state.bookmarks)) state.bookmarks = [];
    state.checks = readJSON(LS.checks, {}) || {};
    var savedRates = readJSON(LS.rates, {}) || {};
    state.rates = savedRates;
    var p = readJSON(LS.prefs, {}) || {};
    for (var k in p) { if (Object.prototype.hasOwnProperty.call(p, k)) state.prefs[k] = p[k]; }
  }

  // ------------------------------------------------------------------ //
  // Helpers
  // ------------------------------------------------------------------ //
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function fmt(str, vars) {
    return String(str).replace(/\{(\w+)\}/g, function (m, k) { return vars && vars[k] != null ? vars[k] : m; });
  }
  function t(key, vars) {
    var dict = I18N[state.lang] || I18N.en;
    var v = dict[key];
    if (v == null) v = I18N.en[key];
    if (v == null) return key;
    if (typeof v === 'string') return fmt(v, vars);
    return v;
  }
  function tPath(path, vars) {
    var parts = path.split('.');
    var dict = I18N[state.lang] || I18N.en;
    var v = dict;
    for (var i = 0; i < parts.length && v != null; i++) v = v[parts[i]];
    if (v == null) { v = I18N.en; for (var j = 0; j < parts.length && v != null; j++) v = v[parts[j]]; }
    return typeof v === 'string' ? fmt(v, vars) : (v == null ? path : v);
  }
  function pick(obj, base) {
    // returns localized field: base (en) or base+'Ko'
    if (state.lang === 'ko' && obj && obj[base + 'Ko'] != null) return obj[base + 'Ko'];
    return obj ? obj[base] : '';
  }
  function countryById(id) {
    var list = state.data.countries;
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return list[0];
  }
  function guideById(id) {
    var list = state.data.guides;
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function guidesByCountry(cid) {
    return state.data.guides.filter(function (g) { return g.country === cid; });
  }
  function fmtNum(v, maxDec) {
    try {
      return new Intl.NumberFormat(state.lang === 'ko' ? 'ko-KR' : 'en-US', {
        minimumFractionDigits: 0, maximumFractionDigits: maxDec == null ? 2 : maxDec
      }).format(v);
    } catch (e) { return String(v); }
  }
  function currencySymbol(code) {
    var list = state.data.currencies;
    for (var i = 0; i < list.length; i++) if (list[i].code === code) return list[i].symbol;
    return code + ' ';
  }
  function money(v, code) {
    var dec;
    if (code === 'KRW' || code === 'VND') dec = 0;
    else if (Math.abs(v) >= 100) dec = 2;
    else if (Math.abs(v) >= 0.01) dec = 2;
    else dec = 4;
    var sym = currencySymbol(code);
    var num = fmtNum(v, dec);
    return sym + num;
  }
  function rateOf(code) {
    if (code === 'KRW') return 1;
    if (state.rates[code] != null && isFinite(state.rates[code]) && state.rates[code] > 0) return Number(state.rates[code]);
    var list = state.data.currencies;
    for (var i = 0; i < list.length; i++) if (list[i].code === code) return list[i].perKrw;
    return 1;
  }
  function toKrw(amount, code) { return amount * rateOf(code); }
  function fromKrw(krw, code) { return krw / rateOf(code); }
  function isBookmarked(id) { return state.bookmarks.indexOf(id) !== -1; }
  function savePrefs() { writeJSON(LS.prefs, state.prefs); }

  var toastTimer = null;
  function toast(msg) {
    var el = $('#toast');
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('show'); }, 1900);
  }

  function haptic() { Native.call('haptic'); }

  function copyText(text) {
    var done = Native.call('copy', text);
    if (done === true || done === 'true') { toast(t('copied')); return; }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(t('copied')); }, function () { toast(t('copied')); });
    } else {
      toast(t('copied'));
    }
  }

  function openExternal(url) {
    if (Native.has('openUrl')) {
      Native.call('openUrl', url);
    } else {
      window.open(url, '_blank', 'noopener');
    }
  }

  // ------------------------------------------------------------------ //
  // Layout: top bar, bottom nav
  // ------------------------------------------------------------------ //
  var TABS = ['guides', 'tools', 'essentials', 'checklist', 'saved'];

  function renderChrome() {
    $('#appSubtitle').textContent = t('subtitle');
    $('#langBtn').textContent = t('langBtn');
    $('#langBtn').setAttribute('aria-label', state.lang === 'ko' ? 'Switch to English' : '한국어로 전환');
    var nav = $('#bottomnav');
    nav.innerHTML = TABS.map(function (id) {
      var active = state.tab === id ? ' active' : '';
      return '<button type="button" class="nav-btn' + active + '" data-action="tab" data-tab="' + id + '" aria-current="' + (state.tab === id ? 'page' : 'false') + '">' +
        '<span class="nav-pill">' + ICON[id] + '</span><span>' + esc(tPath('tabs.' + id)) + '</span></button>';
    }).join('');
  }

  function setTab(tab, opts) {
    if (TABS.indexOf(tab) === -1) tab = 'guides';
    state.tab = tab;
    closeModal();
    render();
    if (!opts || !opts.keepScroll) $('#main').scrollTop = 0;
  }

  function render() {
    renderChrome();
    var main = $('#main');
    if (!state.data) {
      main.innerHTML = '<div class="empty">' + esc(t('loadError')) + '</div>';
      return;
    }
    var html = '';
    if (state.tab === 'guides') html = viewGuides();
    else if (state.tab === 'tools') html = viewTools();
    else if (state.tab === 'essentials') html = viewEssentials();
    else if (state.tab === 'checklist') html = viewChecklist();
    else if (state.tab === 'saved') html = viewSaved();
    main.innerHTML = html;
    afterRender();
  }

  function afterRender() {
    if (state.tab === 'tools') bindTools();
  }

  // ------------------------------------------------------------------ //
  // VIEW: Guides
  // ------------------------------------------------------------------ //
  function viewGuides() {
    var c = countryById(state.country);
    var guides = guidesByCountry(c.id);
    var out = [];
    out.push('<div class="country-scroll" role="tablist">' + state.data.countries.map(function (ct) {
      var active = ct.id === state.country ? ' active' : '';
      return '<button type="button" role="tab" aria-selected="' + (ct.id === state.country ? 'true' : 'false') + '" class="chip' + active + '" style="--c:' + ct.color + '" data-action="country" data-country="' + ct.id + '">' +
        '<span class="chip-code">' + esc(ct.code) + '</span>' + esc(pick(ct, 'name')) + '</button>';
    }).join('') + '</div>');

    out.push('<section class="hero" style="--c:' + c.color + ';--c2:' + c.color2 + '">' +
      '<div class="hero-top"><span class="hero-code">' + esc(c.code) + '</span><h2>' + esc(pick(c, 'name')) + '</h2></div>' +
      '<p class="hero-kicker">' + esc(pick(c, 'tagline')) + '</p>' +
      '<p>' + esc(pick(c, 'intro')) + '</p>' +
      '<div class="hero-meta"><span>' + esc(t('guideCount', { n: guides.length })) + '</span><span>' + esc(t('checked', { date: state.data.meta.checked })) + '</span></div>' +
      '</section>');

    out.push('<h3 class="section-title">' + esc(t('cheatSheet')) + '</h3>');
    (c.compare || []).forEach(function (tbl) {
      var headers = pick(tbl, 'headers');
      var rows = pick(tbl, 'rows');
      out.push('<div class="card compare-card" style="--c:' + c.color + ';--c2:' + c.color2 + '">' +
        '<div class="compare-head"><div class="ct"><span class="dot"></span><h3>' + esc(pick(tbl, 'title')) + '</h3></div></div>' +
        '<div class="table-wrap"><table><thead><tr>' + headers.map(function (h) { return '<th>' + esc(h) + '</th>'; }).join('') + '</tr></thead><tbody>' +
        rows.map(function (r) { return '<tr>' + r.map(function (cell) { return '<td>' + esc(cell) + '</td>'; }).join('') + '</tr>'; }).join('') +
        '</tbody></table></div>' +
        '<div class="compare-note">' + esc(pick(tbl, 'note')) + '</div></div>');
    });

    out.push('<h3 class="section-title">' + esc(t('guidesTitle')) + ' · ' + guides.length + '</h3>');
    guides.forEach(function (g, idx) {
      var saved = isBookmarked(g.id);
      var tags = (g.tags || []).slice(0, 2).map(function (tg) { return '<span class="tag">' + esc(tg) + '</span>'; }).join('');
      var num = (idx + 1 < 10 ? '0' : '') + (idx + 1);
      out.push('<article class="guide-card" style="--c:' + c.color + ';--c2:' + c.color2 + '" data-action="open-guide" data-id="' + esc(g.id) + '">' +
        '<div class="guide-main">' +
        '<span class="guide-num">' + esc(t('guideWord')) + ' ' + num + '</span>' +
        '<h3>' + esc(pick(g, 'title')) + '</h3>' +
        '<p>' + esc(pick(g, 'summary')) + '</p>' +
        '<div class="guide-meta"><span>' + esc(t('readMin', { n: g.readMin })) + '</span>' + tags + '</div>' +
        '</div>' +
        '<button type="button" class="icon-btn' + (saved ? ' saved' : '') + '" data-action="bookmark" data-id="' + esc(g.id) + '" aria-label="' + esc(saved ? t('savedLabel') : t('save')) + '" aria-pressed="' + (saved ? 'true' : 'false') + '">' + ICON.bookmark + '</button>' +
        '</article>');
    });
    return out.join('');
  }

  // ------------------------------------------------------------------ //
  // VIEW: Tools (currency converter + duty-free calculator)
  // ------------------------------------------------------------------ //
  function currencyOptions(selected) {
    return state.data.currencies.map(function (c) {
      return '<option value="' + c.code + '"' + (c.code === selected ? ' selected' : '') + '>' + c.code + ' · ' + esc(pick(c, 'name')) + '</option>';
    }).join('');
  }

  function viewTools() {
    var p = state.prefs;
    var fromCur = p.from || 'USD', toCur = p.to || 'KRW';
    var rules = state.data.dutyRules;
    var ruleId = p.dutyCountry || rules[0].id;
    var rule = rules[0];
    for (var i = 0; i < rules.length; i++) if (rules[i].id === ruleId) rule = rules[i];

    var out = [];
    out.push('<h3 class="section-title">' + esc(t('converter')) + '</h3>');
    out.push('<div class="card pad">' +
      '<div class="field"><label for="convAmount">' + esc(t('amount')) + '</label>' +
      '<input id="convAmount" type="text" inputmode="decimal" autocomplete="off" value="' + esc(p.amount != null ? p.amount : '100') + '"></div>' +
      '<div class="row2">' +
      '<div class="field"><label for="convFrom">' + esc(t('from')) + '</label><select id="convFrom">' + currencyOptions(fromCur) + '</select></div>' +
      '<div class="field"><label for="convTo">' + esc(t('to')) + '</label><select id="convTo">' + currencyOptions(toCur) + '</select></div>' +
      '</div>' +
      '<button type="button" class="swap-btn" data-action="swap-currency" aria-label="' + esc(t('swap')) + '">' + ICON.swap + '</button>' +
      '<div class="calc-result" id="convResult"></div>' +
      '<p class="small muted" style="margin:12px 0 0">' + esc(t('rateNote')) + '</p>' +
      '<div class="btn-row">' +
      '<button type="button" class="btn small secondary" data-action="quick-pair" data-from="USD" data-to="KRW">USD → KRW</button>' +
      '<button type="button" class="btn small secondary" data-action="quick-pair" data-from="JPY" data-to="KRW">JPY → KRW</button>' +
      '<button type="button" class="btn small secondary" data-action="quick-pair" data-from="EUR" data-to="KRW">EUR → KRW</button>' +
      '<button type="button" class="btn small secondary" data-action="quick-pair" data-from="THB" data-to="KRW">THB → KRW</button>' +
      '</div>' +
      '<div class="btn-row"><button type="button" class="btn small" data-action="open-rates">' + esc(t('editRates')) + '</button></div>' +
      '</div>');

    out.push('<h3 class="section-title">' + esc(t('duty')) + '</h3>');
    out.push('<div class="card pad">' +
      '<div class="segmented" id="dutySeg">' + rules.map(function (r) {
        return '<button type="button" class="' + (r.id === rule.id ? 'active' : '') + '" data-action="duty-country" data-id="' + r.id + '">' + esc(pick(r, 'name')) + '</button>';
      }).join('') + '</div>' +
      '<div class="field"><label for="dutyPrice">' + esc(t('price')) + ' · ' + esc(rule.currency) + '</label>' +
      '<input id="dutyPrice" type="text" inputmode="decimal" autocomplete="off" value="' + esc(p.dutyPrice || '') + '" placeholder="' + (rule.id === 'korea' ? '50000' : rule.id === 'japan' ? '10000' : '3000') + '"></div>' +
      '<div class="calc-result" id="dutyResult"></div>' +
      '<p class="small muted" style="margin:12px 0 0">' + esc(pick(rule, 'note')) + '</p>' +
      '</div>');
    return out.join('');
  }

  function parseAmount(str) {
    if (str == null) return NaN;
    var cleaned = String(str).replace(/[,\s₩$¥€£฿]/g, '').replace(/[^\d.\-]/g, '');
    if (cleaned === '' || cleaned === '.' || cleaned === '-') return NaN;
    return parseFloat(cleaned);
  }

  function updateConverter() {
    var p = state.prefs;
    var amount = parseAmount(p.amount);
    var from = p.from, to = p.to;
    var el = $('#convResult');
    if (!el) return;
    var rate = rateOf(from) / rateOf(to); // 1 from = rate to
    var rateStr = fmtNum(rate, rate >= 100 ? 2 : rate >= 1 ? 4 : 6);
    var big = '—';
    if (!isNaN(amount)) {
      var result = toKrw(amount, from) / rateOf(to);
      big = money(result, to);
    }
    var cross = '';
    if (from !== 'KRW' && to !== 'KRW') {
      cross = '<div class="sub">' + esc(money(amount, from) + ' = ' + money(toKrw(isNaN(amount) ? 0 : amount, from), 'KRW')) + '</div>';
    }
    el.innerHTML = '<div class="big">' + esc(big) + '</div>' +
      '<div class="sub">' + esc(isNaN(amount) ? '' : money(amount, from) + ' → ' + to) + '</div>' + cross +
      '<div class="rate-line">' + esc(t('rateLine', { from: from, rate: rateStr, to: to })) + '</div>';
  }

  function currentDutyRule() {
    var rules = state.data.dutyRules;
    for (var i = 0; i < rules.length; i++) if (rules[i].id === state.prefs.dutyCountry) return rules[i];
    return rules[0];
  }

  function updateDuty() {
    var rule = currentDutyRule();
    var el = $('#dutyResult');
    if (!el) return;
    var price = parseAmount(state.prefs.dutyPrice);
    var rate = rule.taxRate;
    var tax = isNaN(price) ? NaN : price * rate / (100 + rate);
    var net = isNaN(price) ? NaN : price - tax;
    var eligible;
    if (rule.minExclusive) eligible = !isNaN(net) && net >= rule.minSpend;
    else eligible = !isNaN(price) && price >= rule.minSpend;

    var status;
    if (isNaN(price)) status = '<span class="duty-status no">' + esc(t('belowMin')) + '</span>';
    else if (eligible) status = '<span class="duty-status ok">✓ ' + esc(t('eligible')) + '</span>';
    else status = '<span class="duty-status no">' + esc(t('belowMin')) + '</span>';

    var cur = rule.currency;
    var sym = currencySymbol(cur);
    var krw;
    if (cur === 'KRW') krw = isNaN(price) ? NaN : price;
    else krw = isNaN(price) ? NaN : fromKrw(toKrw(price, cur), 'KRW');

    el.innerHTML =
      '<div class="big">' + esc(isNaN(price) ? '—' : money(price, cur)) + '</div>' +
      '<div class="sub">' + esc(pick(rule, 'minLabel')) + '</div>' +
      '<div style="margin-top:12px;border-top:1px solid rgba(255,255,255,.18);padding-top:8px">' +
      '<div class="duty-line"><span>' + esc(t('taxIncluded')) + ' (' + rate + '%)</span><span class="v">' + esc(isNaN(tax) ? '—' : sym + fmtNum(tax, cur === 'JPY' || cur === 'KRW' ? 0 : 2)) + '</span></div>' +
      '<div class="duty-line"><span>' + esc(t('netPrice')) + '</span><span class="v">' + esc(isNaN(net) ? '—' : sym + fmtNum(net, cur === 'JPY' || cur === 'KRW' ? 0 : 2)) + '</span></div>' +
      (cur !== 'KRW' ? '<div class="duty-line"><span>' + esc(t('inKrw')) + '</span><span class="v">' + esc(isNaN(krw) ? '—' : '₩' + fmtNum(krw, 0)) + '</span></div>' : '') +
      '</div>' +
      '<div style="margin-top:8px">' + status + '</div>' +
      '<div class="rate-line">' + esc(t('dutyNote')) + '</div>';
  }

  function bindTools() {
    var amountEl = $('#convAmount');
    var fromEl = $('#convFrom');
    var toEl = $('#convTo');
    if (amountEl) {
      amountEl.addEventListener('input', function () {
        state.prefs.amount = amountEl.value;
        savePrefs();
        updateConverter();
      });
    }
    if (fromEl) fromEl.addEventListener('change', function () {
      state.prefs.from = fromEl.value; savePrefs(); updateConverter();
    });
    if (toEl) toEl.addEventListener('change', function () {
      state.prefs.to = toEl.value; savePrefs(); updateConverter();
    });
    var dutyEl = $('#dutyPrice');
    if (dutyEl) {
      dutyEl.addEventListener('input', function () {
        state.prefs.dutyPrice = dutyEl.value;
        savePrefs();
        updateDuty();
      });
    }
    updateConverter();
    updateDuty();
  }

  function openRatesModal() {
    var list = state.data.currencies.filter(function (c) { return c.code !== 'KRW'; });
    var html = '<div class="modal-backdrop" data-action="modal-backdrop">' +
      '<div class="modal" role="dialog" aria-modal="true" aria-label="' + esc(t('ratesTitle')) + '">' +
      '<div class="modal-handle"></div>' +
      '<h3>' + esc(t('ratesTitle')) + '</h3><p>' + esc(t('ratesDesc')) + '</p>' +
      '<div class="rate-grid">' + list.map(function (c) {
        var v = rateOf(c.code);
        return '<div class="rate-item"><label for="rate_' + c.code + '"><span>' + c.code + '</span><span class="muted">' + esc(pick(c, 'name')) + '</span></label>' +
          '<input id="rate_' + c.code + '" data-code="' + c.code + '" type="text" inputmode="decimal" autocomplete="off" value="' + esc(v) + '"></div>';
      }).join('') + '</div>' +
      '<div class="btn-row">' +
      '<button type="button" class="btn" data-action="save-rates">' + esc(t('saveRates')) + '</button>' +
      '<button type="button" class="btn secondary" data-action="reset-rates">' + esc(t('resetRates')) + '</button>' +
      '<button type="button" class="btn secondary" data-action="close-modal">' + esc(t('close')) + '</button>' +
      '</div></div></div>';
    var holder = document.createElement('div');
    holder.id = 'modalHolder';
    holder.innerHTML = html;
    document.body.appendChild(holder);
  }

  function closeModal() {
    var holder = $('#modalHolder');
    if (holder) holder.parentNode.removeChild(holder);
  }

  function saveRatesFromModal() {
    var inputs = $all('#modalHolder input[data-code]');
    var next = {};
    inputs.forEach(function (inp) {
      var v = parseAmount(inp.value);
      if (!isNaN(v) && v > 0) next[inp.getAttribute('data-code')] = v;
    });
    state.rates = next;
    writeJSON(LS.rates, next);
    closeModal();
    toast(t('ratesSaved'));
    if (state.tab === 'tools') { render(); $('#main').scrollTop = 0; }
  }

  // ------------------------------------------------------------------ //
  // VIEW: Essentials (emergency + phrases)
  // ------------------------------------------------------------------ //
  function viewEssentials() {
    var out = [];
    out.push('<h3 class="section-title">' + esc(t('emergency')) + '</h3>');
    out.push('<p class="small muted" style="margin:-4px 4px 10px">' + esc(t('tapDial')) + '</p>');
    state.data.countries.forEach(function (c) {
      out.push('<div class="card compare-card" style="--c:' + c.color + ';--c2:' + c.color2 + '">' +
        '<div class="compare-head"><div class="ct"><span class="dot"></span><h3>' + esc(pick(c, 'name')) + '</h3></div><span class="small muted">' + esc(c.code) + '</span></div>' +
        '<div>' + (c.emergency || []).map(function (e) {
        var display = e.display || e.number;
        return '<a class="emg-item" href="tel:' + esc(e.number) + '" data-action="dial" data-number="' + esc(e.number) + '">' +
          '<span class="emg-num">' + esc(display) + '</span>' +
          '<span class="emg-text"><span class="t">' + esc(pick(e, 'label')) + '</span><span class="s">' + esc(pick(e, 'note') || '') + '</span></span>' +
          '<span class="emg-go">›</span></a>';
      }).join('') + '</div></div>');
    });

    var pLang = state.prefs.phraseLang || 'korea';
    if (!state.data.phrases[pLang]) pLang = 'korea';
    out.push('<h3 class="section-title">' + esc(t('phrases')) + '</h3>');
    out.push('<div class="segmented">' + Object.keys(state.data.phrases).map(function (key) {
      var deck = state.data.phrases[key];
      return '<button type="button" class="' + (key === pLang ? 'active' : '') + '" data-action="phrase-lang" data-lang="' + key + '">' + esc(pick(deck, 'name')) + '</button>';
    }).join('') + '</div>');
    out.push('<p class="small muted" style="margin:-4px 4px 10px">' + esc(t('tapCopy')) + ' · ' + esc(pick(state.data.phrases[pLang], 'scriptLabel')) + '</p>');
    out.push('<div id="phraseList">' + phraseListHtml() + '</div>');
    return out.join('');
  }

  function phraseListHtml() {
    var deckKey = state.prefs.phraseLang || 'korea';
    var deck = state.data.phrases[deckKey] || state.data.phrases.korea;
    var cat = state.prefs.phraseCat || 'all';
    var items = deck.items.filter(function (it) { return cat === 'all' || it.cat === cat; });
    var cats = ['all', 'basic', 'shopping', 'transport', 'emergency'];
    if (deckKey === 'europe') cats = ['all', 'rail', 'basic'];
    var out = [];
    out.push('<div class="segmented">' + cats.map(function (k) {
      var key = k === 'all' ? 'catAll' : k === 'basic' ? 'catBasic' : k === 'shopping' ? 'catShopping' : k === 'transport' ? 'catTransport' : k === 'emergency' ? 'catEmergency' : 'catRail';
      return '<button type="button" class="' + (cat === k ? 'active' : '') + '" data-action="phrase-cat" data-cat="' + k + '">' + esc(t(key)) + '</button>';
    }).join('') + '</div>');
    items.forEach(function (it) {
      var meaning;
      if (state.lang === 'ko') meaning = (deckKey === 'korea') ? it.en : it.ko;
      else meaning = (deckKey === 'europe') ? '' : it.en;
      out.push('<div class="phrase-card" data-action="copy-phrase" data-text="' + esc(it.local) + '">' +
        '<div class="local">' + esc(it.local) + '</div>' +
        (it.roman ? '<div class="roman">' + esc(it.roman) + '</div>' : '') +
        (meaning ? '<div class="meaning">' + esc(meaning) + '</div>' : '') +
        '</div>');
    });
    return out.join('');
  }

  // ------------------------------------------------------------------ //
  // VIEW: Checklist
  // ------------------------------------------------------------------ //
  function checklistTotal() {
    var n = 0;
    state.data.checklist.forEach(function (g) { n += g.items.length; });
    return n;
  }
  function checklistDone() {
    var n = 0;
    state.data.checklist.forEach(function (g) {
      g.items.forEach(function (it) { if (state.checks[it.id]) n++; });
    });
    return n;
  }

  function viewChecklist() {
    var filter = state.prefs.checkFilter || 'all';
    var done = checklistDone(), total = checklistTotal();
    var pct = total ? Math.round(done / total * 100) : 0;
    var out = [];
    out.push('<div class="card progress-wrap" id="checkProgressCard">' +
      '<div class="progress-top"><div><div class="big" id="checkCount">' + esc(t('progress', { done: done, total: total })) + '</div>' +
      '<div class="small muted">' + pct + '%</div></div>' +
      '<button type="button" class="btn small danger" id="resetChecklistBtn" data-action="reset-checklist">' + esc(t('resetChecklist')) + '</button></div>' +
      '<div class="progress-bar"><i id="checkBar" style="width:' + pct + '%"></i></div></div>');

    out.push('<div class="segmented">' + ['all'].concat(state.data.checklist.map(function (g) { return g.id; })).map(function (id) {
      var label;
      if (id === 'all') label = t('allFilter');
      else {
        var grp = null;
        state.data.checklist.forEach(function (g) { if (g.id === id) grp = g; });
        label = grp ? pick(grp, 'title') : id;
      }
      return '<button type="button" class="' + (filter === id ? 'active' : '') + '" data-action="check-filter" data-id="' + id + '">' + esc(label) + '</button>';
    }).join('') + '</div>');

    state.data.checklist.forEach(function (g) {
      if (filter !== 'all' && filter !== g.id) return;
      var gDone = 0;
      g.items.forEach(function (it) { if (state.checks[it.id]) gDone++; });
      out.push('<div class="card check-group" data-group="' + g.id + '">' +
        '<div class="check-head"><h3>' + esc(pick(g, 'title')) + '</h3><span data-group-count="' + g.id + '">' + gDone + ' / ' + g.items.length + '</span></div>' +
        g.items.map(function (it) {
          var checked = !!state.checks[it.id];
          return '<label class="check-row' + (checked ? ' done' : '') + '">' +
            '<input type="checkbox" data-action="check-toggle" data-id="' + it.id + '"' + (checked ? ' checked' : '') + '>' +
            '<span class="check-box">' + ICON.check + '</span>' +
            '<span class="check-text">' + esc(state.lang === 'ko' ? it.ko : it.en) + '</span></label>';
        }).join('') + '</div>');
    });
    return out.join('');
  }

  function updateChecklistProgressUI() {
    var done = checklistDone(), total = checklistTotal();
    var pct = total ? Math.round(done / total * 100) : 0;
    var c = $('#checkCount'); if (c) c.textContent = t('progress', { done: done, total: total });
    var b = $('#checkBar'); if (b) b.style.width = pct + '%';
    var card = $('#checkProgressCard .small'); if (card) card.textContent = pct + '%';
    state.data.checklist.forEach(function (g) {
      var gDone = 0;
      g.items.forEach(function (it) { if (state.checks[it.id]) gDone++; });
      var el = $('[data-group-count="' + g.id + '"]');
      if (el) el.textContent = gDone + ' / ' + g.items.length;
    });
  }

  // ------------------------------------------------------------------ //
  // VIEW: Saved + settings
  // ------------------------------------------------------------------ //
  function viewSaved() {
    var out = [];
    out.push('<h3 class="section-title">' + esc(t('savedGuides')) + '</h3>');
    if (!state.bookmarks.length) {
      out.push('<div class="card empty"><span class="big">🔖</span>' + esc(t('noSaved')) + '</div>');
    } else {
      state.bookmarks.forEach(function (id) {
        var g = guideById(id);
        if (!g) return;
        var c = countryById(g.country);
        out.push('<article class="guide-card" style="--c:' + c.color + ';--c2:' + c.color2 + '" data-action="open-guide" data-id="' + esc(g.id) + '">' +
          '<div class="guide-main"><span class="guide-num">' + esc(pick(c, 'name')) + ' · ' + esc(t('guideWord')) + '</span>' +
          '<h3>' + esc(pick(g, 'title')) + '</h3>' +
          '<div class="guide-meta"><span>' + esc(t('readMin', { n: g.readMin })) + '</span></div></div>' +
          '<button type="button" class="icon-btn saved" data-action="bookmark" data-id="' + esc(g.id) + '" aria-label="' + esc(t('savedLabel')) + '">' + ICON.bookmark + '</button>' +
          '</article>');
      });
    }

    out.push('<h3 class="section-title">' + esc(t('settings')) + '</h3>');
    out.push('<div class="card">' +
      '<button type="button" class="settings-item" data-action="toggle-lang"><span>' + esc(t('language')) +
      '<span class="s-sub">' + (state.lang === 'ko' ? '한국어' : 'English') + '</span></span><span class="chev">' + (state.lang === 'ko' ? 'EN' : '한') + '</span></button>' +
      (Native.has('openPrivacyOptions') ? '<button type="button" class="settings-item" data-action="ad-privacy"><span>' + esc(t('adPrivacy')) +
        '<span class="s-sub">' + esc(t('adPrivacySub')) + '</span></span><span class="chev">›</span></button>' : '') +
      '<button type="button" class="settings-item" data-action="privacy-policy"><span>' + esc(t('privacy')) + '</span><span class="chev">›</span></button>' +
      '<a class="settings-item" href="mailto:frise4u@gmail.com" data-action="mail"><span>' + esc(t('contact')) +
      '<span class="s-sub">frise4u@gmail.com</span></span><span class="chev">›</span></a>' +
      '</div>');

    var version = Native.call('version') || state.data.meta.version || '1.0.0';
    out.push('<h3 class="section-title">' + esc(t('about')) + '</h3>');
    out.push('<div class="card pad">' +
      '<p style="margin:0 0 8px;font-size:14px">' + esc(t('aboutText', { guides: state.data.guides.length })) + '</p>' +
      '<p class="small muted" style="margin:0 0 8px">' + esc(t('offlineNote')) + '</p>' +
      '<p class="small muted" style="margin:0">' + esc(t('version', { v: version })) + ' · ' + esc(t('checked', { date: state.data.meta.checked })) + '</p>' +
      '</div>');
    return out.join('');
  }

  // ------------------------------------------------------------------ //
  // Article
  // ------------------------------------------------------------------ //
  function fetchGuide(id, cb) {
    if (state.articleCache[id]) { cb(state.articleCache[id]); return; }
    fetch('data/guides/' + id + '.json').then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    }).then(function (data) {
      state.articleCache[id] = data;
      cb(data);
    }).catch(function () {
      toast(t('loadError'));
    });
  }

  function openGuide(id) {
    var meta = guideById(id);
    if (!meta) return;
    state.mainScroll = $('#main').scrollTop;
    fetchGuide(id, function (full) {
      state.article = full;
      renderArticle();
      var view = $('#articleView');
      view.classList.remove('hidden');
      view.style.setProperty('--c', countryById(meta.country).color);
      view.style.setProperty('--c2', countryById(meta.country).color2);
      view.setAttribute('aria-hidden', 'false');
      $('#articleScroll').scrollTop = 0;
      Native.call('onGuideOpened', id);
    });
  }

  function closeArticle() {
    if (!state.article) return;
    state.article = null;
    var view = $('#articleView');
    view.classList.add('hidden');
    view.setAttribute('aria-hidden', 'true');
    $('#main').scrollTop = state.mainScroll || 0;
  }

  function renderArticle() {
    var g = state.article;
    if (!g) return;
    var c = countryById(g.country);
    var saved = isBookmarked(g.id);
    var title = state.lang === 'ko' ? g.titleKo : g.title;
    var summary = state.lang === 'ko' ? g.summaryKo : g.summary;

    $('#articleBarTitle').textContent = title;
    $('#articleBack').innerHTML = ICON.back;
    $('#articleBack').setAttribute('aria-label', t('back'));
    $('#articleShare').innerHTML = ICON.share;
    $('#articleShare').setAttribute('aria-label', t('share'));

    var related = state.data.guides.filter(function (x) { return x.country === g.country && x.id !== g.id; }).slice(0, 4);

    var parts = [];
    parts.push('<div class="crumb">' + esc(pick(c, 'name')) + ' · ' + esc(t('guideWord')) + '</div>');
    parts.push('<h1>' + esc(title) + '</h1>');
    parts.push('<div class="article-meta">' +
      '<span class="pill">' + esc(t('readMin', { n: g.readMin })) + '</span>' +
      '<span class="pill">' + esc(t('checkedOn', { date: g.checked })) + '</span>' +
      '<button type="button" class="btn small ' + (saved ? '' : 'secondary') + '" id="articleBookmark" data-action="bookmark" data-id="' + esc(g.id) + '">' + esc(saved ? '★ ' + t('savedLabel') : '☆ ' + t('save')) + '</button>' +
      '</div>');
    if (state.lang === 'ko') {
      parts.push('<div class="ko-note">' + esc(t('koNote')) + '</div>');
      parts.push('<p class="article-summary-ko">' + esc(summary) + '</p>');
    } else if (summary) {
      parts.push('<p class="article-summary-ko">' + esc(summary) + '</p>');
    }
    parts.push('<div class="article-content">' + g.html + '</div>');
    if (related.length) {
      parts.push('<div class="related"><h3>' + esc(t('related', { country: pick(c, 'name') })) + '</h3>' +
        related.map(function (r) {
          return '<a href="#" data-action="open-guide" data-id="' + esc(r.id) + '">' + esc(pick(r, 'title')) + '</a>';
        }).join('') + '</div>');
    }
    parts.push('<p class="article-footnote">' + esc(t('footnote', { date: g.checked })) + '</p>');
    $('#articleBody').innerHTML = parts.join('');
  }

  function toggleBookmark(id) {
    var i = state.bookmarks.indexOf(id);
    var added;
    if (i === -1) { state.bookmarks.unshift(id); added = true; }
    else { state.bookmarks.splice(i, 1); added = false; }
    writeJSON(LS.bookmarks, state.bookmarks);
    haptic();
    toast(added ? t('savedLabel') : t('removedLabel'));
    // update all star buttons for this id
    $all('[data-action="bookmark"][data-id="' + id + '"]').forEach(function (btn) {
      btn.classList.toggle('saved', added);
      btn.setAttribute('aria-pressed', added ? 'true' : 'false');
      if (btn.id === 'articleBookmark') {
        btn.className = 'btn small ' + (added ? '' : 'secondary');
        btn.textContent = added ? '★ ' + t('savedLabel') : '☆ ' + t('save');
      } else {
        btn.setAttribute('aria-label', added ? t('savedLabel') : t('save'));
      }
    });
    if (state.tab === 'saved') render();
  }

  function shareArticle() {
    var g = state.article;
    if (!g) return;
    var title = state.lang === 'ko' ? g.titleKo : g.title;
    var summary = state.lang === 'ko' ? g.summaryKo : g.summary;
    var text = title + '\n\n' + summary + '\n\n' + t('shareSuffix');
    if (Native.has('share')) {
      Native.call('share', text);
    } else if (navigator.share) {
      navigator.share({ title: title, text: text }).catch(function () {});
    } else {
      copyText(text);
    }
  }

  // ------------------------------------------------------------------ //
  // Language
  // ------------------------------------------------------------------ //
  function toggleLanguage() {
    state.lang = state.lang === 'ko' ? 'en' : 'ko';
    try { localStorage.setItem(LS.lang, state.lang); } catch (e) { /* ignore */ }
    document.documentElement.lang = state.lang;
    render();
    if (state.article) renderArticle();
  }

  // ------------------------------------------------------------------ //
  // Global events (delegation)
  // ------------------------------------------------------------------ //
  function onClick(e) {
    var target = e.target;
    var actionEl = target.closest ? target.closest('[data-action]') : null;
    var anchor = target.closest ? target.closest('a[href]') : null;

    // external / tel / mailto links inside articles or settings
    if (anchor && !anchor.getAttribute('data-action')) {
      var href = anchor.getAttribute('href') || '';
      if (/^(https?:|tel:|mailto:)/i.test(href)) {
        e.preventDefault();
        openExternal(href);
        return;
      }
    }
    if (!actionEl) return;
    var action = actionEl.getAttribute('data-action');

    if (action === 'tab') {
      setTab(actionEl.getAttribute('data-tab'));
    } else if (action === 'country') {
      state.country = actionEl.getAttribute('data-country');
      render();
      $('#main').scrollTop = 0;
      haptic();
    } else if (action === 'open-guide') {
      e.preventDefault();
      openGuide(actionEl.getAttribute('data-id'));
    } else if (action === 'bookmark') {
      e.preventDefault();
      e.stopPropagation();
      toggleBookmark(actionEl.getAttribute('data-id'));
    } else if (action === 'swap-currency') {
      var a = state.prefs.from; state.prefs.from = state.prefs.to; state.prefs.to = a;
      savePrefs(); render(); $('#main').scrollTop = 0;
    } else if (action === 'quick-pair') {
      state.prefs.from = actionEl.getAttribute('data-from');
      state.prefs.to = actionEl.getAttribute('data-to');
      savePrefs(); render(); $('#main').scrollTop = 0;
    } else if (action === 'open-rates') {
      openRatesModal();
    } else if (action === 'save-rates') {
      saveRatesFromModal();
    } else if (action === 'reset-rates') {
      state.rates = {};
      writeJSON(LS.rates, {});
      closeModal();
      toast(t('ratesReset'));
      if (state.tab === 'tools') render();
    } else if (action === 'close-modal' || action === 'modal-backdrop') {
      if (action === 'modal-backdrop' && e.target !== actionEl) return;
      closeModal();
    } else if (action === 'duty-country') {
      state.prefs.dutyCountry = actionEl.getAttribute('data-id');
      savePrefs(); render(); $('#main').scrollTop = 0;
    } else if (action === 'phrase-lang') {
      state.prefs.phraseLang = actionEl.getAttribute('data-lang');
      state.prefs.phraseCat = 'all';
      savePrefs(); render();
    } else if (action === 'phrase-cat') {
      state.prefs.phraseCat = actionEl.getAttribute('data-cat');
      savePrefs();
      var list = $('#phraseList');
      if (list) {
        list.innerHTML = phraseListHtml();
        // re-render the category segmented control
        var seg = actionEl.parentNode;
        $all('button', seg).forEach(function (b) {
          b.classList.toggle('active', b.getAttribute('data-cat') === state.prefs.phraseCat);
        });
      }
    } else if (action === 'copy-phrase') {
      copyText(actionEl.getAttribute('data-text'));
      haptic();
    } else if (action === 'dial') {
      e.preventDefault();
      openExternal('tel:' + actionEl.getAttribute('data-number'));
    } else if (action === 'mail') {
      e.preventDefault();
      openExternal(anchor ? anchor.getAttribute('href') : 'mailto:frise4u@gmail.com');
    } else if (action === 'check-filter') {
      state.prefs.checkFilter = actionEl.getAttribute('data-id');
      savePrefs(); render();
    } else if (action === 'reset-checklist') {
      var now = Date.now();
      if (now - state.resetArmed < 3000) {
        state.checks = {};
        writeJSON(LS.checks, {});
        state.resetArmed = 0;
        toast(t('checklistReset'));
        render();
      } else {
        state.resetArmed = now;
        actionEl.textContent = t('confirmReset');
        setTimeout(function () {
          var btn = $('#resetChecklistBtn');
          if (btn) btn.textContent = t('resetChecklist');
        }, 3000);
      }
    } else if (action === 'toggle-lang') {
      toggleLanguage();
    } else if (action === 'ad-privacy') {
      Native.call('openPrivacyOptions');
    } else if (action === 'privacy-policy') {
      if (window.Android) openExternal('https://github.com/ones4u/practical-travel-guide-app/blob/main/store-assets/privacy-policy.md');
      else openExternal('privacy.html');
    }
  }

  function onChange(e) {
    var el = e.target;
    if (!el || !el.getAttribute) return;
    if (el.getAttribute('data-action') === 'check-toggle') {
      var id = el.getAttribute('data-id');
      if (el.checked) state.checks[id] = true; else delete state.checks[id];
      writeJSON(LS.checks, state.checks);
      var row = el.closest('.check-row');
      if (row) row.classList.toggle('done', el.checked);
      updateChecklistProgressUI();
      haptic();
    }
  }

  // ------------------------------------------------------------------ //
  // Android back button
  // ------------------------------------------------------------------ //
  window.onAndroidBack = function () {
    if ($('#modalHolder')) { closeModal(); return 'handled'; }
    if (state.article) { closeArticle(); return 'handled'; }
    if (state.tab !== 'guides') { setTab('guides'); return 'handled'; }
    return 'exit';
  };

  // ------------------------------------------------------------------ //
  // Boot
  // ------------------------------------------------------------------ //
  function init() {
    loadState();
    document.documentElement.lang = state.lang;
    document.addEventListener('click', onClick);
    document.addEventListener('change', onChange);
    $('#langBtn').addEventListener('click', toggleLanguage);
    $('#articleBack').addEventListener('click', closeArticle);
    $('#articleShare').addEventListener('click', shareArticle);

    render();
    fetch('data/index.json').then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    }).then(function (data) {
      state.data = data;
      // sanity: make sure stored species/prefs exist
      if (!data.countries.some(function (c) { return c.id === state.country; })) state.country = data.countries[0].id;
      render();
    }).catch(function () {
      render();
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
