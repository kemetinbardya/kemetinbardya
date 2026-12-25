/* Language routing for KEMET IN BARDYA.
   Arabic pages send visitors whose browser is not Arabic to the English
   counterpart of the same page. A manual choice (English / Arabic link)
   is remembered and always wins. Bots are never redirected. */
(function () {
  var KEY = 'kib_lang';
  try {
    document.addEventListener('click', function (e) {
      var a = e.target && e.target.closest ? e.target.closest('a[hreflang]') : null;
      if (!a) return;
      var l = (a.getAttribute('hreflang') || '').toLowerCase();
      if (l === 'ar' || l === 'en') {
        try { localStorage.setItem(KEY, l); } catch (_) {}
      }
    }, true);

    var lang = (document.documentElement.getAttribute('lang') || '').toLowerCase();
    if (lang.indexOf('ar') !== 0) return;              /* only Arabic pages route */
    var ua = navigator.userAgent || '';
    if (/bot|crawl|spider|slurp|google|bing|yandex|baidu|duckduck|facebookexternalhit|embedly|preview/i.test(ua)) return;
    if (navigator.webdriver) return;
    var stored = null;
    try { stored = localStorage.getItem(KEY); } catch (_) {}
    if (stored) return;                                 /* a manual choice wins */
    var langs = navigator.languages || [navigator.language || ''];
    var first2 = langs.slice(0, 2).map(function (s) { return String(s).toLowerCase(); });
    if (first2.some(function (s) { return s.indexOf('ar') === 0; })) return;
    var target = document.documentElement.getAttribute('data-en') || '';
    if (!target) return;
    var url;
    try { url = new URL(target, location.href); } catch (_) { return; }
    if (url.href === location.href) return;             /* never loop */
    location.replace(url.href);
  } catch (_) {}
})();
