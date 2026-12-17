// Independent client for static pages. No framework, runtime imports, or trackers.
(() => {
  'use strict';
  const $ = (sel, root = document) => root.querySelector(sel);
  const all = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const french = document.documentElement.lang.startsWith('fr');
  const translate = (en, fr) => french ? fr : en;
  const header = $('.site-header');

  function desktopNavigation() {
    const menus = all('[data-menu]', header);
    for (const menu of menus) {
      const button = $('[data-menu-trigger]', menu);
      const panel = $('[data-menu-panel]', menu);
      let timeout;

      function toggle(show) {
        clearTimeout(timeout);
        panel.classList.toggle('open', show);
        button.setAttribute('aria-expanded', String(show));
        if (show) {
          for (const other of menus) {
            if (menu !== other) {
              $('[data-menu-trigger]', other).setAttribute('aria-expanded', 'false');
              $('[data-menu-panel]', other).classList.remove('open');
            }
          }
          // Keep the card inside smaller desktop viewports.
          panel.style.left = '';
          const excess = panel.getBoundingClientRect().right - innerWidth + 8;
          if (excess > 0 && getComputedStyle(header).getPropertyValue('--constrain-menu')) panel.style.left = (-22 - Math.ceil(excess)) + 'px';
        }
      }

      function closeSoon() {
        clearTimeout(timeout);
        timeout = setTimeout(() => toggle(false), 140);
      }
      menu.addEventListener('mouseenter', () => toggle(true));
      menu.addEventListener('mouseleave', closeSoon);
      menu.addEventListener('focusin', () => clearTimeout(timeout));
      menu.addEventListener('focusout', e => {
        if (!menu.contains(e.relatedTarget)) closeSoon();
      });
      menu.addEventListener('keydown', e => {
        if (e.key === 'Escape' && panel.classList.contains('open')) {
          e.preventDefault();
          toggle(false);
          button.focus();
        }
      });
      menu.addEventListener('click', e => {
        toggle(button.contains(e.target) && (e.detail !== 0 || !panel.classList.contains('open')));
      });
      document.addEventListener('pointerdown', e => {
        if (!menu.contains(e.target)) toggle(false);
      });
    }
  }

  // The overlay uses a short selection from desktop navigation, in the
  // original order, so both versions pick up changes to the shared header.
  function mobileNavigation() {
    const trigger = $('.nav-burger', header);
    const groups = all('[data-menu]', header).map(menu => all('.menu-link', menu));
    const choices = [
      ['Services', groups[0].slice(0, 4)],
      [translate('Equipment & industries', 'Équipement et secteurs'),
        [groups[1][0], groups[2][0], groups[3][0]]],
      [translate('Resources', 'Ressources'),
        [groups[4][0], groups[5][0], groups[5][3], groups[5][4]]]
    ];
    const overlay = document.createElement('div');
    overlay.id = 'mobile-nav';
    overlay.innerHTML = '<button type="button" aria-label="Close">×</button><nav></nav>';
    const nav = $('nav', overlay);
    const closeButton = $('button', overlay);
    for (const [label, links] of choices) {
      const group = document.createElement('div');
      const title = document.createElement('span');
      title.className = 'kicker-sm';
      title.textContent = label;
      group.append(title);
      for (const source of links) {
        const link = source.cloneNode(true);
        link.removeAttribute('class');
        group.append(link);
      }
      nav.append(group);
    }
    const languages = document.createElement('div');
    languages.className = 'languages';
    for (const source of all('.header-lang a', header)) {
      const link = source.cloneNode(true);
      link.removeAttribute('style');
      if (link.textContent === translate('EN', 'FR')) link.setAttribute('aria-current', 'page');
      languages.append(link);
    }
    const quote = $('.header-cta', header).cloneNode(false);
    quote.className = 'pill-cta';
    quote.removeAttribute('style');
    quote.removeAttribute('data-magnet');
    quote.textContent = translate('Get a quote', 'Demander une soumission');
    nav.append(languages, quote);
    function hide() {
      overlay.remove();
      trigger.setAttribute('aria-expanded', 'false');
      trigger.focus({preventScroll: true});
    }
    trigger.addEventListener('click', () => {
      if (overlay.isConnected) return hide();
      header.after(overlay);
      trigger.setAttribute('aria-expanded', 'true');
      closeButton.focus({preventScroll: true});
    });
    overlay.addEventListener('click', e => {
      if (e.target.closest('a,button')) hide();
    });
    overlay.addEventListener('keydown', e => {
      if (e.key === 'Escape') hide();
      if (e.key === 'Tab') {
        if (e.shiftKey && e.target === closeButton) { e.preventDefault(); quote.focus(); }
        if (!e.shiftKey && e.target === quote) { e.preventDefault(); closeButton.focus(); }
      }
    });
    window.addEventListener('resize', () => {
      if (overlay.isConnected && getComputedStyle(trigger).display === 'none') hide();
    });
  }

  function questions() {
    for (const button of all('[data-acc-group] button')) {
      const answer = button.nextElementSibling;
      const symbol = $('[aria-hidden]', button);
      let expanded = button.getAttribute('aria-expanded') === 'true';
      function measure() {
        if (expanded) answer.style.height = answer.scrollHeight + 'px';
      }
      measure();
      if (window.ResizeObserver) new ResizeObserver(measure).observe(answer.firstElementChild);
      button.addEventListener('click', () => {
        expanded = !expanded;
        button.setAttribute('aria-expanded', String(expanded));
        answer.style.transitionDelay = expanded ? '0s' : '0s, 0s, 0.55s';
        answer.style.height = expanded ? answer.scrollHeight + 'px' : '0px';
        answer.style.opacity = expanded ? '1' : '0';
        answer.style.visibility = expanded ? 'visible' : 'hidden';
        symbol.textContent = expanded ? '−' : '+';
        symbol.style.background = expanded ? 'rgba(234,242,241,.12)' : 'transparent';
      });
    }
  }

  function intro() {
    const loader = $('[data-loader]');
    if (!loader) return;
    let seen;
    try { seen = sessionStorage.getItem('tca-seen'); } catch {}
    if (reduced || seen) {
      loader.style.display = 'none';
      return;
    }
    const bar = $('[data-loader-bar]', loader);
    const counter = $('[data-loader-num]', loader);
    const word = $('[data-loader-word]', loader);
    // Both live language versions use the English opening sequence.
    const words = [word.textContent, 'Serviced.', 'Stocked.'];
    let index = 0, value = 0;
    bar.style.transition = 'transform 2.1s cubic-bezier(.5,0,.2,1)';
    requestAnimationFrame(() => { bar.style.transform = 'scaleX(1)'; });
    const progress = setInterval(() => {
      value = Math.min(100, value + 3 + 9 * Math.random());
      counter.textContent = String(Math.round(value)).padStart(3, '0');
      if (index < 2 && value > 33 * (1 + index)) {
        index++;
        word.style.transition = 'transform .45s var(--wipe-ease),opacity .3s';
        word.style.transform = 'translateY(-110%)';
        word.style.opacity = '0';
        setTimeout(() => {
          word.textContent = words[index];
          word.style.transition = 'none';
          word.style.transform = 'translateY(110%)';
          requestAnimationFrame(() => {
            word.style.transition = 'transform .5s var(--ease),opacity .3s';
            word.style.transform = 'translateY(0)';
            word.style.opacity = '1';
          });
        }, 300);
      }
      if (value === 100) {
        clearInterval(progress);
        loader.style.clipPath = 'inset(0 0 100% 0)';
        loader.style.opacity = '.9';
        setTimeout(() => {
          loader.style.display = 'none';
          try { sessionStorage.setItem('tca-seen', '1'); } catch {}
        }, 900);
      }
    }, 190);
  }

  function reveal() {
    const entries = all('[data-reveal]');
    const show = el => { el.dataset.shown = '1'; };
    if (reduced || !window.IntersectionObserver) return entries.forEach(show);
    const later = el => setTimeout(() => show(el), Number(el.dataset.delay || 0));
    const observer = new IntersectionObserver(changes => {
      for (const change of changes) if (change.isIntersecting) {
        later(change.target);
        observer.unobserve(change.target);
      }
    }, {rootMargin: '0px 0px -10% 0px', threshold: .06});
    for (const el of entries) {
      const rect = el.getBoundingClientRect();
      if (rect.top < .95 * innerHeight && rect.bottom > 0) later(el);
      else observer.observe(el);
    }
    setTimeout(() => { observer.disconnect(); entries.forEach(show); }, 2600);
  }

  function updateSteps(section) {
    const steps = all('[data-step]', section);
    if (!steps.length) return;
    const pin = $('[data-sticky]', section);
    const rect = section.getBoundingClientRect();
    const offset = pin ? parseFloat(getComputedStyle(pin).top) || 0 : innerHeight * .3;
    const run = rect.height - (pin ? pin.offsetHeight : innerHeight * .6);
    const ratio = Math.max(0, Math.min(1, (offset - rect.top) / (run || 1)));
    const canvas = $('canvas', section);
    if (canvas) canvas.dataset.ratio = String(ratio);
    const bar = $('[data-scrub-bar]', section);
    if (bar) bar.style.width = (100 * ratio).toFixed(1) + '%';
    const active = Math.min(steps.length - 1, Math.floor(ratio * steps.length));
    steps.forEach((el, i) => {
      if (section.dataset.scrub === 'swap') el.style.opacity = active === i ? '1' : '0';
      else {
        el.style.opacity = active === i ? '1' : '.3';
        el.style.background = active === i ? '#10303A' : '#0C2229';
        el.style.borderColor = active === i ? 'rgba(88,168,184,.45)' : 'rgba(234,242,241,.12)';
      }
    });
    all('[data-dot]', section).forEach((el, i) => {
      el.style.background = active === i ? '#8FD3DF' : 'rgba(234,242,241,.22)';
    });
  }

  function scrollEffects() {
    const progress = $('[data-progress]');
    const sections = all('[data-bg]');
    const moving = reduced ? [] : all('[data-para]');
    const steps = all('[data-scrub]');
    let scheduled = false;
    function update() {
      scheduled = false;
      const height = innerHeight;
      const scrollable = document.documentElement.scrollHeight - height;
      if (progress) progress.style.width = (scrollable > 0 ? scrollY * 100 / scrollable : 0).toFixed(2) + '%';
      for (const el of moving) {
        const rect = el.getBoundingClientRect();
        if (rect.bottom < -200 || rect.top > height + 200) continue;
        const y = ((height - rect.height) / 2 - rect.top) * Number(el.dataset.para);
        el.style.transform = 'translate3d(0,' + y.toFixed(1) + 'px,0)';
      }
      steps.forEach(updateSteps);
      const section = sections.find(el => {
        const rect = el.getBoundingClientRect();
        return rect.top <= height * .45 && rect.bottom >= height * .45;
      });
      if (section) {
        document.body.style.backgroundColor = section.dataset.bg;
        if (header) header.classList.toggle('on-light', section.dataset.bg === '#F4F1EA');
      }
    }
    function schedule() {
      if (!scheduled) { scheduled = true; requestAnimationFrame(update); }
    }
    update();
    for (const type of ['scroll', 'resize', 'load', 'pageshow']) addEventListener(type, schedule, {passive: true});
  }

  function pointerEffects() {
    for (const tile of all('[data-tile]')) {
      const glow = document.createElement('span');
      glow.className = 'tile-glow';
      tile.prepend(glow);
      const edge = document.createElement('span');
      edge.className = 'tile-edge';
      tile.append(edge);
      tile.addEventListener('mousemove', e => {
        const box = tile.getBoundingClientRect();
        glow.style.left = e.clientX - box.left + 'px';
        glow.style.top = e.clientY - box.top + 'px';
      });
      tile.addEventListener('mouseenter', () => { edge.style.transformOrigin = 'left'; });
      tile.addEventListener('mouseleave', () => { edge.style.transformOrigin = 'right'; });
    }
    for (const link of all('[data-magnet]')) {
      const strength = Number(link.dataset.magnet || .3);
      link.addEventListener('mousemove', e => {
        const box = link.getBoundingClientRect();
        const x = (e.clientX - box.left - box.width / 2) * strength;
        const y = (e.clientY - box.top - box.height / 2) * strength;
        link.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
      });
      link.addEventListener('mouseleave', () => { link.style.transform = 'translate(0,0)'; });
    }
    if (!matchMedia('(pointer:fine)').matches) return;
    const dot = document.createElement('div');
    dot.className = 'tca-cursor point';
    const ring = document.createElement('div');
    ring.className = 'tca-cursor ring';
    document.body.append(dot, ring);
    document.body.style.cursor = 'none';
    let x = innerWidth / 2, y = innerHeight / 2, a = x, b = y, frame;
    const place = (el, x, y) => {
      el.style.transform = 'translate(' + x + 'px,' + y + 'px) translate(-50%,-50%)';
    };
    function follow() {
      a += (x - a) * .2;
      b += (y - b) * .2;
      place(ring, a.toFixed(1), b.toFixed(1));
      frame = Math.abs(a - x) + Math.abs(b - y) > .05 ? requestAnimationFrame(follow) : null;
    }
    follow();
    document.addEventListener('mousemove', e => {
      x = e.clientX;
      y = e.clientY;
      place(dot, x, y);
      if (!frame) follow();
    });
    document.addEventListener('mouseover', e => {
      ring.classList.toggle('over', Boolean(e.target.closest('a,button,input,select,textarea,[data-image-slot]')));
    });
  }

  if (header) {
    desktopNavigation();
    mobileNavigation();
  }
  intro();
  questions();
  reveal();
  scrollEffects();
  if (!reduced) pointerEffects();
})();
