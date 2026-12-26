/* nav-mobile.js - on a phone the bar keeps the wordmark and the language
   link, and everything else moves into a menu behind one button. */
(function () {
  'use strict';
  var bar = document.querySelector('nav.bar');
  if (!bar) return;
  var isAr = (document.documentElement.lang || 'ar').indexOf('ar') === 0;
  var ORDER = ['book', 'hymns', 'firsts', 'about', 'downloads'];
  var LABELS = {
    hymns: isAr ? 'الترانيم' : 'Hymns',
    firsts: 'The First Time in History',
    about: isAr ? 'عن الموقع' : 'About',
    downloads: 'Downloads'
  };
  var SLUG = { hymns: 'hymns', firsts: 'firsts', about: 'about', downloads: 'downloads' };

  function kindOf(a) {
    var h = (a.getAttribute('href') || '').split('#')[0].split('?')[0];
    var m = h.match(/([a-z0-9-]+)\.html$/i);
    if (!m) return null;
    var slug = m[1].replace(/-en$/, '');
    if (slug === 'nun' || slug === 'atum') return 'book';
    return null;
  }

  var kids = bar.children, book = null, prefix = '';
  for (var i = 0; i < kids.length; i++) {
    var a = kids[i];
    if (a.tagName !== 'A') continue;
    var h = a.getAttribute('href') || '';
    if (!prefix && h.indexOf('/') !== -1) prefix = h.slice(0, h.lastIndexOf('/') + 1);
    if (a.hasAttribute('data-lang-link') || a.className.indexOf('wordmark') !== -1) continue;
    if (!book && kindOf(a) === 'book') book = a;
  }

  var btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'nav-m-btn';
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-controls', 'nav-m-menu');
  btn.setAttribute('aria-label', isAr ? 'القائمة' : 'Menu');
  for (var b = 0; b < 3; b++) {
    var bar1 = document.createElement('span');
    bar1.className = 'nav-m-bar';
    bar1.setAttribute('aria-hidden', 'true');
    btn.appendChild(bar1);
  }

  var panel = document.createElement('div');
  panel.className = 'nav-m';
  panel.id = 'nav-m-menu';
  for (var j = 0; j < ORDER.length; j++) {
    var k = ORDER[j], href = null, label = LABELS[k];
    if (k === 'book') {
      if (!book) continue;
      href = book.getAttribute('href');
      label = (book.textContent || '').trim();
    } else {
      href = prefix + SLUG[k] + (isAr ? '' : '-en') + '.html';
    }
    var link = document.createElement('a');
    link.setAttribute('href', href);
    link.textContent = label;
    panel.appendChild(link);
  }
  if (!panel.children.length) return;

  bar.appendChild(btn);
  bar.appendChild(panel);

  function set(open) {
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) bar.classList.add('is-open'); else bar.classList.remove('is-open');
  }
  btn.addEventListener('click', function (e) {
    e.preventDefault();
    set(btn.getAttribute('aria-expanded') !== 'true');
  });
  panel.addEventListener('click', function (e) {
    if (e.target && e.target.tagName === 'A') set(false);
  });
  document.addEventListener('click', function (e) {
    if (!bar.contains(e.target)) set(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' || e.keyCode === 27) set(false);
  });
  var mq = window.matchMedia('(min-width:760px)');
  var off = function () { if (mq.matches) set(false); };
  if (mq.addEventListener) mq.addEventListener('change', off);
  else if (mq.addListener) mq.addListener(off);
})();
