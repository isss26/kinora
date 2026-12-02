
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  var T = (document.getElementById('kinora-i18n') || { dataset: {} }).dataset;

  function csrfToken(form) {
    var input = (form || document).querySelector('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : '';
  }

  function postForm(form) {
    return fetch(form.action, {
      method: 'POST',
      body: new FormData(form),
      headers: { 'X-Requested-With': 'fetch', 'Accept': 'application/json', 'X-CSRFToken': csrfToken(form) },
      credentials: 'same-origin'
    }).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    });
  }

  function initIntro() {
    var root = document.documentElement;
    if (!root.classList.contains('is-intro')) return;
    try { sessionStorage.setItem('kinora-intro', '1'); } catch (e) {}
    var intro = document.querySelector('.intro');
    function done() {
      if (!intro) return;
      intro.classList.add('is-done');
      setTimeout(function () { root.classList.remove('is-intro'); }, 650);
    }
    setTimeout(done, reduceMotion ? 0 : 1300);
  }

  function applyThemeColor() {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', getComputedStyle(document.body).getPropertyValue('--bg').trim() || '#14162B');
  }
  function initTheme() {
    var form = document.querySelector('[data-theme-form]');
    applyThemeColor();

    var profileTheme = document.querySelector('select[name="theme"]');
    if (profileTheme) profileTheme.form.addEventListener('submit', function () {
      try { localStorage.removeItem('kinora-theme'); } catch (err) {}
    });
    if (!form) return;
    var input = form.querySelector('[data-theme-value]');
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var root = document.documentElement;
      var next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
      function swap() {
        root.setAttribute('data-theme', next);
        applyThemeColor();
      }
      if (document.startViewTransition && !reduceMotion) document.startViewTransition(swap);
      else swap();
      try { localStorage.setItem('kinora-theme', next); } catch (err) {}
      input.value = next;
      postForm(form).catch(function () {});
      input.value = next === 'light' ? 'dark' : 'light';
    });
  }

  function initNav() {
    var nav = document.querySelector('[data-nav]');
    if (!nav) return;
    var ticking = false;
    function update() {
      nav.classList.toggle('is-scrolled', window.scrollY > 24);
      ticking = false;
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { requestAnimationFrame(update); ticking = true; }
    }, { passive: true });
    update();
  }

  function initDropdowns() {
    var items = $all('[data-dropdown]');
    items.forEach(function (d) {
      d.addEventListener('toggle', function () {
        if (d.open) items.forEach(function (o) { if (o !== d) o.open = false; });
      });
    });
    document.addEventListener('click', function (e) {
      items.forEach(function (d) { if (d.open && !d.contains(e.target)) d.open = false; });
    });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      items.forEach(function (d) {
        if (d.open) { d.open = false; d.querySelector('summary').focus(); }
      });
    });
  }

  function initSearch() {
    $all('[data-search]').forEach(function (form) {
      var input = form.querySelector('.search__input');
      var list = form.querySelector('.search__list');
      var url = form.getAttribute('data-suggest-url');
      var timer = null, active = -1, lastQuery = '', controller = null;

      function close() {
        list.hidden = true;
        input.setAttribute('aria-expanded', 'false');
        active = -1;
      }
      function render(results, q) {
        list.innerHTML = '';
        if (!results.length) {
          var empty = document.createElement('li');
          empty.className = 'search__empty';
          empty.textContent = T.nothingFound;
          list.appendChild(empty);
        }
        results.forEach(function (r, i) {
          var li = document.createElement('li');
          li.className = 'search__item';
          li.setAttribute('role', 'option');
          li.id = list.id + '-' + i;
          var a = document.createElement('a');
          a.href = r.url;
          if (r.poster) {
            var img = document.createElement('img');
            img.className = 'search__thumb';
            img.src = r.poster;
            img.alt = '';
            img.loading = 'lazy';
            a.appendChild(img);
          } else {
            var ph = document.createElement('span');
            ph.className = 'search__thumb';
            a.appendChild(ph);
          }
          var text = document.createElement('span');
          var name = document.createElement('span');
          name.className = 'search__name';
          name.textContent = r.title;
          var type = document.createElement('span');
          type.className = 'search__type';
          type.textContent = r.type === 'cinema' ? T.cinema : T.movie;
          text.appendChild(name);
          text.appendChild(type);
          a.appendChild(text);
          li.appendChild(a);
          list.appendChild(li);
        });
        var all = document.createElement('li');
        all.className = 'search__all';
        var link = document.createElement('a');
        link.href = form.action + '?q=' + encodeURIComponent(q);
        link.textContent = T.allResults;
        all.appendChild(link);
        list.appendChild(all);
        list.hidden = false;
        input.setAttribute('aria-expanded', 'true');
        active = -1;
      }
      function load() {
        var q = input.value.trim();
        if (q.length < 2) { close(); return; }
        if (q === lastQuery && !list.hidden) return;
        lastQuery = q;
        if (controller) controller.abort();
        controller = window.AbortController ? new AbortController() : null;
        fetch(url + '?q=' + encodeURIComponent(q), { headers: { 'Accept': 'application/json' }, signal: controller && controller.signal })
          .then(function (r) { return r.json(); })
          .then(function (data) { if (input.value.trim() === q) render(data.results || [], q); })
          .catch(function () {});
      }
      function highlight(n) {
        var options = $all('.search__item', list);
        if (!options.length) return;
        active = (n + options.length) % options.length;
        options.forEach(function (o, i) { o.setAttribute('aria-selected', String(i === active)); });
        input.setAttribute('aria-activedescendant', options[active].id);
      }

      input.addEventListener('input', function () {
        clearTimeout(timer);
        timer = setTimeout(load, 220);
      });
      input.addEventListener('focus', function () { if (input.value.trim().length >= 2) load(); });
      input.addEventListener('keydown', function (e) {
        if (list.hidden) return;
        if (e.key === 'ArrowDown') { e.preventDefault(); highlight(active + 1); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); highlight(active - 1); }
        else if (e.key === 'Escape') { close(); }
        else if (e.key === 'Enter' && active >= 0) {
          e.preventDefault();
          var link = $all('.search__item', list)[active].querySelector('a');
          if (link) window.location.href = link.href;
        }
      });
      document.addEventListener('click', function (e) { if (!form.contains(e.target)) close(); });
    });
  }

  function dismiss(el) {
    el.classList.add('is-leaving');
    setTimeout(function () { el.remove(); }, 260);
  }
  function initFlashes() {
    $all('.flash').forEach(function (flash) {
      var btn = flash.querySelector('.flash__close');
      if (btn) btn.addEventListener('click', function () { dismiss(flash); });
      if (!flash.classList.contains('flash--danger')) {
        var timer = setTimeout(function () { dismiss(flash); }, 6000);
        flash.addEventListener('mouseenter', function () { clearTimeout(timer); });
      }
    });
  }

  function initPageTransitions() {
    if (reduceMotion) return;
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[href]');
      if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      if (a.target && a.target !== '_self') return;
      if (a.hasAttribute('download') || a.getAttribute('href').charAt(0) === '#') return;
      if (a.origin !== location.origin) return;
      if (a.pathname === location.pathname && a.search === location.search && a.hash) return;
      e.preventDefault();
      document.body.classList.add('is-leaving');
      setTimeout(function () { window.location.href = a.href; }, 150);
    });

    window.addEventListener('pageshow', function () { document.body.classList.remove('is-leaving'); });
  }

  function initReveal() {
    var nodes = $all('[data-reveal]');
    if (!('IntersectionObserver' in window) || reduceMotion) {
      nodes.forEach(function (n) { n.classList.add('is-visible'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -40px 0px', threshold: 0.05 });
    nodes.forEach(function (n) { io.observe(n); });
  }

  function initImages() {
    $all('img[data-img]').forEach(function (img) {
      var box = img.parentNode;
      function ok() { img.classList.add('is-loaded'); box.classList.add('is-loaded'); }
      function fail() { img.remove(); box.classList.add('is-loaded'); }
      if (img.complete) { if (img.naturalWidth) ok(); else fail(); }
      else {
        img.addEventListener('load', ok);
        img.addEventListener('error', fail);
      }
    });
  }

  function initTilt() {
    if (!finePointer || reduceMotion) return;
    $all('[data-tilt]').forEach(function (card) {
      var poster = card.querySelector('.poster');
      if (!poster) return;
      card.addEventListener('pointermove', function (e) {
        var r = poster.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width - 0.5;
        var y = (e.clientY - r.top) / r.height - 0.5;
        poster.style.setProperty('--ry', (x * 10).toFixed(2) + 'deg');
        poster.style.setProperty('--rx', (-y * 10).toFixed(2) + 'deg');
      });
      card.addEventListener('pointerleave', function () {
        poster.style.setProperty('--ry', '0deg');
        poster.style.setProperty('--rx', '0deg');
      });
    });
    $all('[data-magnetic]').forEach(function (btn) {
      btn.addEventListener('pointermove', function (e) {
        var r = btn.getBoundingClientRect();
        var x = e.clientX - r.left - r.width / 2;
        var y = e.clientY - r.top - r.height / 2;
        btn.style.transform = 'translate(' + (x * 0.18).toFixed(1) + 'px,' + (y * 0.25).toFixed(1) + 'px)';
      });
      btn.addEventListener('pointerleave', function () { btn.style.transform = ''; });
    });
  }

  function youtubeEmbed(url) {
    var m = /(?:youtu\.be\/|v=|embed\/|shorts\/)([\w-]{11})/.exec(url || '');
    return m ? 'https://www.youtube-nocookie.com/embed/' + m[1] + '?autoplay=1&rel=0' : '';
  }
  function initModals() {
    $all('[data-trailer]').forEach(function (btn) {
      var dialog = document.getElementById(btn.getAttribute('aria-controls'));
      var src = youtubeEmbed(btn.getAttribute('data-trailer'));
      if (!dialog || !dialog.showModal || !src) return;
      var frame = dialog.querySelector('[data-trailer-frame]');
      btn.addEventListener('click', function (e) {
        e.preventDefault();
        frame.innerHTML = '';
        var iframe = document.createElement('iframe');
        iframe.src = src;
        iframe.title = btn.getAttribute('data-title') || '';
        iframe.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
        iframe.allowFullscreen = true;
        frame.appendChild(iframe);
        dialog.showModal();

        fetch(btn.href, { credentials: 'same-origin' }).catch(function () {});
      });
      dialog.addEventListener('close', function () { frame.innerHTML = ''; });
      dialog.addEventListener('click', function (e) { if (e.target === dialog) dialog.close(); });
      $all('[data-close]', dialog).forEach(function (c) { c.addEventListener('click', function () { dialog.close(); }); });
    });
  }

  function initToggles() {
    $all('form[data-toggle]').forEach(function (form) {
      var btn = form.querySelector('button');
      var label = form.querySelector('[data-toggle-label]');
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        btn.classList.add('is-busy');
        postForm(form).then(function (data) {
          btn.classList.toggle('is-active', data.active);
          btn.setAttribute('aria-pressed', String(data.active));
          if (label) label.textContent = data.active ? btn.getAttribute('data-on') : btn.getAttribute('data-off');
        }).catch(function () { form.submit(); })
          .then(function () { btn.classList.remove('is-busy'); });
      });
    });
  }

  function initRatingInputs() {
    $all('select[name="rating"], select[name="comfort"]').forEach(function (select) {
      var box = document.createElement('div');
      box.className = 'rating-input';
      box.setAttribute('role', 'radiogroup');
      var label = document.querySelector('label[for="' + select.id + '"]');
      box.setAttribute('aria-label', label ? label.textContent.trim() : T.rating);
      var caption = document.createElement('span');
      caption.className = 'rating-input__label';
      var buttons = [];

      function paint(value) {
        buttons.forEach(function (b, i) {
          b.classList.toggle('is-on', i < value);
          b.setAttribute('aria-checked', String(i + 1 === Number(select.value)));
          b.tabIndex = (i + 1 === (Number(select.value) || 1)) ? 0 : -1;
        });
        caption.textContent = value ? value + ' ' + T.ofTen : T.chooseRating;
      }
      for (var v = 1; v <= 10; v++) {
        (function (n) {
          var b = document.createElement('button');
          b.type = 'button';
          b.className = 'rating-input__btn';
          b.setAttribute('role', 'radio');
          b.setAttribute('aria-label', n + ' ' + T.ofTen);
          b.textContent = n;
          b.addEventListener('click', function () { select.value = String(n); paint(n); });
          b.addEventListener('mouseenter', function () { paint(n); });
          buttons.push(b);
          box.appendChild(b);
        })(v);
      }
      box.addEventListener('mouseleave', function () { paint(Number(select.value) || 0); });
      box.addEventListener('keydown', function (e) {
        var cur = Number(select.value) || 0;
        if (e.key === 'ArrowRight' || e.key === 'ArrowUp') cur = Math.min(10, cur + 1);
        else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') cur = Math.max(1, cur - 1);
        else return;
        e.preventDefault();
        select.value = String(cur);
        paint(cur);
        buttons[cur - 1].focus();
      });
      box.appendChild(caption);
      select.insertAdjacentElement('afterend', box);
      select.classList.add('visually-hidden');
      select.setAttribute('tabindex', '-1');
      select.setAttribute('aria-hidden', 'true');
      paint(Number(select.value) || 0);
    });
  }

  var ICON_EYE = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>';
  var ICON_EYE_OFF = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3l18 18"/><path d="M10.6 5.1A10.6 10.6 0 0 1 12 5c6.4 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.1M6.6 6.6C3.7 8.4 2 12 2 12s3.6 7 10 7a9.7 9.7 0 0 0 5.4-1.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';
  function initPasswords() {
    $all('input[type="password"]').forEach(function (input) {
      var wrap = document.createElement('div');
      wrap.className = 'password-wrap';
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'password-toggle';
      btn.setAttribute('aria-label', T.showPassword);
      btn.innerHTML = ICON_EYE;
      btn.addEventListener('click', function () {
        var hidden = input.type === 'password';
        input.type = hidden ? 'text' : 'password';
        btn.innerHTML = hidden ? ICON_EYE_OFF : ICON_EYE;
        btn.setAttribute('aria-label', hidden ? T.hidePassword : T.showPassword);
      });
      wrap.appendChild(btn);
    });
  }

  function initSeatMap() {
    var map = document.querySelector('[data-seatmap]');
    if (!map) return;
    var tip = document.createElement('div');
    tip.className = 'seat-tip';
    tip.setAttribute('role', 'tooltip');
    document.body.appendChild(tip);
    var output = document.querySelector('[data-seat-output]');
    var links = $all('[data-buy]');

    function describe(seat) {
      var d = seat.dataset;
      return T.row + ' ' + d.row + ', ' + T.seat.toLowerCase() + ' ' + d.number + ' · ' + d.category +
        ' · ' + (d.price ? d.price + ' TJS' : T.priceUnknown);
    }
    function show(e) {
      var seat = e.currentTarget, r = seat.getBoundingClientRect();
      tip.textContent = describe(seat);
      tip.style.left = (r.left + r.width / 2) + 'px';
      tip.style.top = r.top + 'px';
      tip.classList.add('is-visible');
    }
    function hide() { tip.classList.remove('is-visible'); }

    $all('.seat[data-row]', map).forEach(function (seat) {
      seat.addEventListener('mouseenter', show);
      seat.addEventListener('focus', show);
      seat.addEventListener('mouseleave', hide);
      seat.addEventListener('blur', hide);
      seat.addEventListener('click', function () {
        $all('.seat.is-selected', map).forEach(function (s) { s.classList.remove('is-selected'); s.setAttribute('aria-pressed', 'false'); });
        seat.classList.add('is-selected');
        seat.setAttribute('aria-pressed', 'true');
        var label = 'R' + seat.dataset.row + '-' + seat.dataset.number;
        if (output) output.textContent = describe(seat);
        links.forEach(function (a) {
          var url = new URL(a.href, location.href);
          url.searchParams.set('seat', label);
          a.href = url.pathname + url.search;
        });
      });
    });
    window.addEventListener('scroll', hide, { passive: true });
  }

  function initConfirm() {
    document.addEventListener('submit', function (e) {
      var msg = e.target.getAttribute && e.target.getAttribute('data-confirm');
      if (msg && !window.confirm(msg)) e.preventDefault();
    });
  }

  function initAvatarsAndErrors() {
    $all('.avatar[data-name]').forEach(function (a) {
      var s = a.getAttribute('data-name') || '', h = 0;
      for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
      a.setAttribute('data-tone', String(h % 5));
    });
    var first = document.querySelector('.form-row.has-error input, .form-row.has-error select, .form-row.has-error textarea');
    if (first) first.focus();
  }

  document.addEventListener('DOMContentLoaded', function () {
    initIntro();
    initTheme();
    initNav();
    initDropdowns();
    initSearch();
    initFlashes();
    initPageTransitions();
    initReveal();
    initImages();
    initTilt();
    initModals();
    initToggles();
    initRatingInputs();
    initPasswords();
    initSeatMap();
    initConfirm();
    initAvatarsAndErrors();
  });
})();
