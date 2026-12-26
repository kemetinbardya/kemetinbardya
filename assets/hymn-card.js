/* hymn-card.js — a papyrus card with one play button, one hymn playing at a time.
   Markup it expects:
     <div class="hymn-card">
       <figure class="hymn-card-art"><img src="..." alt="..." width height loading="lazy"><figcaption>...</figcaption></figure>
       <div class="hymn-card-body">
         <h3 class="hymn-card-title">...</h3>
         <p class="hymn-card-meta">...</p>
         <button class="hymn-card-play" type="button" aria-pressed="false"
                 data-play="شغّل الترنيمة" data-pause="إيقاف">
           <span class="hymn-card-icon" aria-hidden="true"></span>
           <span class="hymn-card-bars" aria-hidden="true"><i></i><i></i><i></i></span>
           <span class="hymn-card-label">شغّل الترنيمة</span>
         </button>
         <p class="hymn-card-status" role="status" aria-live="polite"></p>
         <audio preload="none" src="..."></audio>
       </div>
     </div>
   No autoplay: the button is the only thing that starts sound, which is what iOS needs. */
(function () {
  'use strict';

  var CSS = [
    '.hymn-card{margin:1.7em 0;background:#e9dcc2;border-radius:3px;overflow:hidden;box-shadow:0 1px 2px rgba(0,0,0,.18)}',
    '.hymn-card-art{margin:0;position:relative;background:#e9dcc2}',
    '.hymn-card-art img{display:block;width:100%;height:auto;max-height:68vh;object-fit:contain;margin:0 auto}',
    '.hymn-card-art figcaption{padding:10px 16px 0;font-size:.86rem;line-height:1.6;color:#4a3a28}',
    '.hymn-card-note{margin:9px 16px 13px;padding:9px 11px;border:1px solid rgba(43,29,19,.3);border-inline-start:3px solid rgba(43,29,19,.55);border-radius:2px;background:rgba(43,29,19,.06);font-size:.85rem;font-weight:600;line-height:1.7;color:#2b1d13}',
    '.hymn-card-body{padding:14px 16px 18px}',
    '.hymn-card-title{margin:0 0 3px;font-size:1.06rem;line-height:1.4;color:#2b1d13}',
    '.hymn-card-meta{margin:0 0 13px;font-size:.85rem;color:#5a4832}',
    '.hymn-card-play{display:inline-flex;align-items:center;gap:10px;min-height:44px;padding:10px 20px;border:1px solid rgba(43,29,19,.35);border-radius:999px;background:#f7efdb;color:#2b1d13;font:inherit;font-size:.95rem;cursor:pointer}',
    '.hymn-card-play:hover{background:#fffaee}',
    '.hymn-card-play:focus-visible{outline:2px solid #14625e;outline-offset:2px}',
    '.hymn-card-icon{width:0;height:0;border-style:solid;border-width:7px 0 7px 12px;border-color:transparent transparent transparent #2b1d13}',
    '.hymn-card.is-playing .hymn-card-icon{width:12px;height:14px;border:0;background:linear-gradient(#2b1d13,#2b1d13) left center/4px 100% no-repeat,linear-gradient(#2b1d13,#2b1d13) right center/4px 100% no-repeat}',
    '.hymn-card-bars{display:none;align-items:flex-end;gap:2px;height:14px}',
    '.hymn-card.is-playing .hymn-card-bars{display:inline-flex}',
    '.hymn-card-bars i{display:block;width:3px;background:#14625e;transform-origin:bottom;animation:hymn-card-bar 900ms ease-in-out infinite}',
    '.hymn-card-bars i:nth-child(1){height:40%}',
    '.hymn-card-bars i:nth-child(2){height:100%;animation-delay:150ms}',
    '.hymn-card-bars i:nth-child(3){height:65%;animation-delay:300ms}',
    '@keyframes hymn-card-bar{0%,100%{transform:scaleY(.35)}50%{transform:scaleY(1)}}',
    '.hymn-card-status{margin:9px 0 0;font-size:.84rem;color:#5a4832;min-height:1.2em}',
    '@media (prefers-reduced-motion:reduce){.hymn-card-bars i{animation:none}}'
  ].join('\n');

  function injectStyle() {
    if (document.getElementById('hymn-card-style')) return;
    var s = document.createElement('style');
    s.id = 'hymn-card-style';
    s.appendChild(document.createTextNode(CSS));
    document.head.appendChild(s);
  }

  var playingNow = null;

  function setState(card, on) {
    card.classList.toggle('is-playing', on);
    var btn = card.querySelector('.hymn-card-play');
    var label = card.querySelector('.hymn-card-label');
    if (btn) btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    if (label && btn) {
      var playText = btn.getAttribute('data-play') || 'شغّل الترنيمة';
      var pauseText = btn.getAttribute('data-pause') || 'إيقاف';
      label.textContent = on ? pauseText : playText;
    }
  }

  function setup(card) {
    var audio = card.querySelector('audio');
    var btn = card.querySelector('.hymn-card-play');
    var status = card.querySelector('.hymn-card-status');
    if (!audio || !btn || btn.getAttribute('data-wired') === '1') return;
    btn.setAttribute('data-wired', '1');

    btn.addEventListener('click', function () {
      if (audio.paused) {
        if (playingNow && playingNow !== audio) { try { playingNow.pause(); } catch (e) {} }
        var p = audio.play();
        if (p && typeof p.catch === 'function') {
          p.catch(function () {
            setState(card, false);
            if (status) status.textContent = 'مش قادر يشغّل الصوت. جرّب تاني.';
          });
        }
        playingNow = audio;
      } else {
        audio.pause();
      }
    });

    audio.addEventListener('play', function () { setState(card, true); if (status) status.textContent = 'الترنيمة شغالة.'; });
    audio.addEventListener('pause', function () { setState(card, false); if (status) status.textContent = ''; });
    audio.addEventListener('ended', function () { setState(card, false); if (status) status.textContent = 'خلصت الترنيمة.'; });
  }

  function init() {
    injectStyle();
    var cards = document.querySelectorAll('.hymn-card');
    for (var i = 0; i < cards.length; i++) setup(cards[i]);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
