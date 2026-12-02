
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function initHero() {
    var hero = document.querySelector('[data-hero]');
    if (!hero) return;
    var slides = $all('[data-hero-slide]', hero);
    var dots = $all('[data-hero-dot]', hero);
    if (slides.length < 2) return;
    var delay = parseInt(hero.getAttribute('data-delay'), 10) || 7000;
    hero.style.setProperty('--hero-delay', delay + 'ms');
    var current = 0, timer = null, paused = false;

    function go(n) {
      current = (n + slides.length) % slides.length;
      slides.forEach(function (s, i) {
        var on = i === current;
        s.classList.toggle('is-active', on);
        s.setAttribute('aria-hidden', String(!on));

        $all('a, button', s).forEach(function (el) { el.tabIndex = on ? 0 : -1; });
      });
      dots.forEach(function (d, i) {
        d.classList.remove('is-active');
        void d.offsetWidth;
        d.classList.toggle('is-active', i === current);
        d.setAttribute('aria-selected', String(i === current));
      });
      schedule();
    }
    function schedule() {
      clearTimeout(timer);
      if (!paused && !reduceMotion) timer = setTimeout(function () { go(current + 1); }, delay);
    }
    function pause(state) {
      paused = state;
      hero.classList.toggle('is-paused', state);
      if (state) clearTimeout(timer); else schedule();
    }

    dots.forEach(function (d, i) { d.addEventListener('click', function () { go(i); }); });
    var prev = hero.querySelector('[data-hero-prev]');
    var next = hero.querySelector('[data-hero-next]');
    if (prev) prev.addEventListener('click', function () { go(current - 1); });
    if (next) next.addEventListener('click', function () { go(current + 1); });
    hero.addEventListener('mouseenter', function () { pause(true); });
    hero.addEventListener('mouseleave', function () { pause(false); });
    hero.addEventListener('focusin', function () { pause(true); });
    hero.addEventListener('focusout', function () { pause(false); });
    document.addEventListener('visibilitychange', function () { pause(document.hidden); });

    var startX = null;
    hero.addEventListener('touchstart', function (e) { startX = e.touches[0].clientX; }, { passive: true });
    hero.addEventListener('touchend', function (e) {
      if (startX === null) return;
      var dx = e.changedTouches[0].clientX - startX;
      if (Math.abs(dx) > 50) go(current + (dx < 0 ? 1 : -1));
      startX = null;
    });

    if (reduceMotion) hero.classList.add('is-paused');
    go(0);
  }

  function initStage() {
    var stage = document.querySelector('[data-stage]');
    if (!stage) return;
    var items = $all('[data-stage-item]', stage);
    var n = items.length;
    if (!n) return;
    var current = 0;

    function layout() {
      var narrow = stage.clientWidth < 640;
      items.forEach(function (item, i) {
        var d = i - current;
        if (d > n / 2) d -= n;
        if (d < -n / 2) d += n;
        var abs = Math.abs(d);
        var shift = narrow ? 52 : 62;
        item.style.transform = 'translate(-50%, -50%) translateX(' + (d * shift) + '%) translateZ(' + (-abs * 180) + 'px) rotateY(' + (-d * 24) + 'deg)';
        item.style.zIndex = String(100 - abs);
        item.style.opacity = abs > 3 ? '0' : '1';
        item.classList.toggle('is-center', d === 0);
        item.setAttribute('aria-hidden', String(d !== 0));
        var link = item.querySelector('a');
        if (link) link.tabIndex = d === 0 ? 0 : -1;
      });
    }
    function go(k) {
      current = ((k % n) + n) % n;
      layout();
    }

    var prev = document.querySelector('[data-stage-prev]');
    var next = document.querySelector('[data-stage-next]');
    if (prev) prev.addEventListener('click', function () { go(current - 1); });
    if (next) next.addEventListener('click', function () { go(current + 1); });

    stage.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') { e.preventDefault(); go(current - 1); }
      if (e.key === 'ArrowRight') { e.preventDefault(); go(current + 1); }
    });

    var startX = null, moved = 0;
    stage.addEventListener('pointerdown', function (e) {
      startX = e.clientX;
      moved = 0;
    });
    window.addEventListener('pointermove', function (e) {
      if (startX === null) return;
      moved = e.clientX - startX;
      if (Math.abs(moved) > 8) stage.classList.add('is-dragging');
    });
    window.addEventListener('pointerup', function () {
      if (startX === null) return;
      if (Math.abs(moved) > 40) go(current - (Math.round(moved / 140) || (moved < 0 ? -1 : 1)));
      startX = null;
      stage.classList.remove('is-dragging');
    });

    stage.addEventListener('click', function (e) {
      if (Math.abs(moved) > 8) { e.preventDefault(); e.stopPropagation(); return; }
      var item = e.target.closest('[data-stage-item]');
      if (item && !item.classList.contains('is-center')) {
        e.preventDefault();
        go(items.indexOf(item));
      }
    }, true);

    window.addEventListener('resize', layout);
    layout();
  }

  document.addEventListener('DOMContentLoaded', function () {
    initHero();
    initStage();
  });
})();
