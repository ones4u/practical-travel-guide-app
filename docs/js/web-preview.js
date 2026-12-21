/* Practical Travel Guide — GitHub Pages web test edition
 *
 * The Android app hands the bundled WebView a native bridge at window.Android.
 * In the browser there is no such object, so this file provides the web
 * fallback window.PTGBridge with the same method names (onGuideOpened, share,
 * openUrl, copy, haptic, openPrivacyOptions, version) and adds a light preview
 * of the app's AdMob placement:
 *   - a test banner pinned below the bottom navigation, and
 *   - a test interstitial modal on every 4th guide opened.
 * No real ad request is made. Only Google's official test unit IDs are shown.
 * The Android app bundle (app/src/main/assets/www) is not touched by this file.
 */
(function () {
  'use strict';

  var BANNER_UNIT = 'ca-app-pub-3940256099942544/6300978111';
  var INTERSTITIAL_UNIT = 'ca-app-pub-3940256099942544/1033173712';
  var EVERY_N = 4;

  var guideOpenCount = 0;

  document.documentElement.classList.add('ptg-web');

  // ------------------------------------------------------------------ //
  // Helpers
  // ------------------------------------------------------------------ //
  function lang() {
    var stored = null;
    try { stored = localStorage.getItem('ptg_lang'); } catch (e) { /* ignore */ }
    if (stored === 'ko' || stored === 'en') return stored;
    return (navigator.language || '').toLowerCase().indexOf('ko') === 0 ? 'ko' : 'en';
  }

  function showToast(msg) {
    var el = document.getElementById('toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(function () { el.classList.remove('show'); }, 1900);
  }

  function legacyCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
    } catch (e) { /* ignore */ }
  }

  function copyToClipboard(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(function () { legacyCopy(text); });
    } else {
      legacyCopy(text);
    }
  }

  // ------------------------------------------------------------------ //
  // Bottom AdMob test-banner preview
  // ------------------------------------------------------------------ //
  function refreshBannerText() {
    var ko = lang() === 'ko';
    var title = document.getElementById('ptgAdTitle');
    if (!title) return;
    document.getElementById('ptgAdTitle').textContent = ko ? 'AdMob 테스트 배너 미리보기' : 'AdMob test banner preview';
    document.getElementById('ptgAdSub').textContent = ko ? 'Google 공식 테스트 광고 · 실제 광고 요청 없음' : 'Official Google test ad · no real ad requests';
    document.getElementById('ptgAdCta').textContent = ko ? '광고 안내' : 'About ads';
    var banner = document.getElementById('ptgAdBanner');
    if (banner) banner.setAttribute('aria-label', ko ? 'AdMob 테스트 배너 미리보기' : 'AdMob test banner preview');
  }

  function injectBanner() {
    var shell = document.getElementById('shell');
    if (!shell || document.getElementById('ptgAdBanner')) return;
    var banner = document.createElement('aside');
    banner.id = 'ptgAdBanner';
    banner.className = 'ptg-ad-banner';
    banner.setAttribute('role', 'complementary');
    banner.innerHTML =
      '<div class="ptg-ad-inner">' +
      '<span class="ptg-ad-tag">Test Ad</span>' +
      '<div class="ptg-ad-copy"><strong id="ptgAdTitle"></strong><span id="ptgAdSub"></span></div>' +
      '<button type="button" class="ptg-ad-cta" id="ptgAdCta"></button>' +
      '</div>';
    shell.appendChild(banner);
    document.getElementById('ptgAdCta').addEventListener('click', function () { openInfoModal('ads'); });
    refreshBannerText();
  }

  // ------------------------------------------------------------------ //
  // Test interstitial modal (every 4th guide opened — same cadence as app)
  // ------------------------------------------------------------------ //
  function closeInterstitial() {
    var el = document.getElementById('ptgInterstitial');
    if (el && el.parentNode) el.parentNode.removeChild(el);
  }

  function showInterstitial() {
    if (document.getElementById('ptgInterstitial')) return;
    var ko = lang() === 'ko';
    var overlay = document.createElement('div');
    overlay.id = 'ptgInterstitial';
    overlay.className = 'ptg-interstitial';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', ko ? 'Google 테스트 전면 광고' : 'Google test interstitial ad');
    overlay.innerHTML =
      '<div class="ptg-interstitial-card">' +
      '<div class="ptg-interstitial-top">' +
      '<span class="ptg-ad-tag">Test Ad</span>' +
      '<span class="ptg-ad-meta">Google AdMob</span>' +
      '<button type="button" class="ptg-interstitial-close" id="ptgInterstitialClose" aria-label="' + (ko ? '광고 닫기' : 'Close ad') + '">✕</button>' +
      '</div>' +
      '<div class="ptg-interstitial-creative">' +
      '<span class="ptg-interstitial-kicker">' + (ko ? 'Google AdMob · 테스트 전면 광고' : 'Google AdMob · test interstitial') + '</span>' +
      '<h2>' + (ko ? '전면 광고 테스트 미리보기' : 'Interstitial test preview') + '</h2>' +
      '<p>' + (ko ? '가이드를 4번 열 때마다 실제 앱에서는 이 자리에 AdMob 전면 광고가 표시됩니다.' : 'In the Android app an AdMob interstitial appears here after every 4th guide you open.') + '</p>' +
      '</div>' +
      '<div class="ptg-interstitial-body">' +
      '<p>' + (ko ? '지금 화면은 GitHub Pages 웹 테스트판 미리보기입니다. 실제 광고 요청은 전송되지 않으며, Google 공식 테스트 광고 단위 ID만 표시합니다.' : 'This is the GitHub Pages web test edition. No ad request is sent; only Google\'s official test unit ID is shown.') + '</p>' +
      '<code>' + INTERSTITIAL_UNIT + '</code>' +
      '<div class="ptg-interstitial-actions"><button type="button" class="ptg-btn-primary" id="ptgInterstitialOk">' + (ko ? '닫고 계속하기' : 'Close and continue') + '</button></div>' +
      '</div>' +
      '</div>';
    document.body.appendChild(overlay);
    document.getElementById('ptgInterstitialClose').addEventListener('click', closeInterstitial);
    document.getElementById('ptgInterstitialOk').addEventListener('click', closeInterstitial);
  }

  // ------------------------------------------------------------------ //
  // Web-preview info sheet (ad notice / GDPR notice)
  // ------------------------------------------------------------------ //
  function closeInfoModal() {
    var el = document.getElementById('ptgInfoModal');
    if (el && el.parentNode) el.parentNode.removeChild(el);
  }

  function openInfoModal(kind) {
    closeInfoModal();
    var ko = lang() === 'ko';
    var title, body;
    if (kind === 'privacy') {
      title = ko ? '광고 개인정보 설정 (GDPR)' : 'Ad privacy settings (GDPR)';
      body =
        '<p>' + (ko ? '웹 테스트판에서는 Google UMP 동의 대화상자가 열리지 않습니다. 실제 Android 앱은 첫 실행 때 동의 창을 띄우고, 저장 → 광고 개인정보 설정 (GDPR)에서 언제든 동의를 바꿀 수 있습니다.' : 'The web test edition does not open Google\'s UMP consent dialog. In the Android app the consent form appears on first launch and can be changed any time under Saved → Ad privacy settings (GDPR).') + '</p>' +
        '<p>' + (ko ? '테스트판은 실제 광고를 요청하지 않으며, 하단 배너와 4회 열람 시 전면 광고 모달은 미리보기입니다. 북마크·체크리스트·환율·언어 설정은 이 브라우저(localStorage)에만 저장됩니다.' : 'This preview sends no real ad requests; the bottom banner and the interstitial after every 4th guide are visual previews. Bookmarks, checklist, rates and language are stored only in this browser (localStorage).') + '</p>';
    } else {
      title = ko ? '테스트 광고 안내' : 'About the test ads';
      body =
        '<p>' + (ko ? '하단 배너와 가이드 4회 열람 시 뜨는 전면 광고 모달은 Android 앱의 AdMob 배치를 웹에서 미리 보여 주는 것입니다. 실제 광고 요청은 전송되지 않습니다.' : 'The bottom banner and the full-screen modal shown on every 4th guide opened are a web preview of the Android app\'s AdMob placement. No real ad request is sent.') + '</p>' +
        '<p>' + (ko ? 'Android 앱은 Google 공식 테스트 광고 단위 ID를 사용합니다. 배너 <code>' + BANNER_UNIT + '</code> · 전면 <code>' + INTERSTITIAL_UNIT + '</code>. 출시 전 AdMob 콘솔의 실제 ID로 교체합니다.' : 'The Android app uses Google\'s official test ad units: banner <code>' + BANNER_UNIT + '</code> · interstitial <code>' + INTERSTITIAL_UNIT + '</code>. Replace them with the real AdMob console IDs before publishing.') + '</p>';
    }
    var holder = document.createElement('div');
    holder.id = 'ptgInfoModal';
    holder.className = 'modal-backdrop ptg-info-backdrop';
    holder.innerHTML =
      '<div class="modal ptg-info-modal" role="dialog" aria-modal="true" aria-label="' + title + '">' +
      '<div class="modal-handle"></div>' +
      '<h3>' + title + '</h3>' + body +
      '<div class="ptg-info-actions">' +
      '<button type="button" class="btn" data-ptg-privacy>' + (ko ? '개인정보처리방침 보기' : 'View privacy policy') + '</button>' +
      '<button type="button" class="btn secondary" data-ptg-close>' + (ko ? '닫기' : 'Close') + '</button>' +
      '</div></div>';
    document.body.appendChild(holder);
    holder.addEventListener('click', function (e) {
      if (e.target === holder) { closeInfoModal(); return; }
      var closeBtn = e.target.closest ? e.target.closest('[data-ptg-close]') : null;
      if (closeBtn) { closeInfoModal(); return; }
      var privacyBtn = e.target.closest ? e.target.closest('[data-ptg-privacy]') : null;
      if (privacyBtn) {
        closeInfoModal();
        window.open('privacy.html', '_blank', 'noopener');
      }
    });
  }

  // ------------------------------------------------------------------ //
  // window.PTGBridge — web fallback for the Android WebView bridge
  // ------------------------------------------------------------------ //
  window.PTGBridge = {
    onGuideOpened: function (id) {
      guideOpenCount++;
      if (guideOpenCount % EVERY_N === 0) showInterstitial();
      return true;
    },
    share: function (text) {
      if (navigator.share) {
        try { navigator.share({ text: text }).catch(function () {}); return true; } catch (e) { /* fall back */ }
      }
      copyToClipboard(text);
      showToast(lang() === 'ko' ? '공유할 내용을 복사했습니다' : 'Copied text to share');
      return true;
    },
    openUrl: function (url) {
      try { window.open(url, '_blank', 'noopener'); } catch (e) { window.location.href = url; }
      return true;
    },
    copy: function (text) {
      copyToClipboard(text);
      return true;
    },
    haptic: function () {
      try { if (navigator.vibrate) navigator.vibrate(12); } catch (e) { /* ignore */ }
      return true;
    },
    openPrivacyOptions: function () {
      openInfoModal('privacy');
      return true;
    },
    version: function () {
      return '1.0.0 (web preview)';
    }
  };

  // ------------------------------------------------------------------ //
  // Boot & small listeners
  // ------------------------------------------------------------------ //
  function boot() {
    injectBanner();
    if (window.MutationObserver) {
      try {
        new MutationObserver(refreshBannerText).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
      } catch (e) { /* ignore */ }
    }
  }

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' && e.keyCode !== 27) return;
    if (document.getElementById('ptgInterstitial')) { closeInterstitial(); return; }
    if (document.getElementById('ptgInfoModal')) closeInfoModal();
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
