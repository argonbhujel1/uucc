(function () {
  var d = document, h = d.querySelector('.site-header');
  var toggle = d.querySelector('.nav-toggle'), nav = d.getElementById('primary-nav');
  function setNav(open) {
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    nav.classList.toggle('open', open);
    d.body.classList.toggle('nav-open', open);
  }
  if (toggle && nav) {
    toggle.addEventListener('click', function () { setNav(toggle.getAttribute('aria-expanded') !== 'true'); });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape') { setNav(false); toggle.focus(); } });
    nav.addEventListener('click', function (e) { if (e.target.closest('a')) setNav(false); });
  }
  function onScroll() { h.classList.toggle('scrolled', window.scrollY > 8); }
  onScroll(); window.addEventListener('scroll', onScroll, { passive: true });

  // Staggered reveal for the service list only (one orchestrated moment, not every section)
  var items = d.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && items.length) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: 0.15 });
    items.forEach(function (el, i) { el.style.transitionDelay = (i % 8) * 50 + 'ms'; io.observe(el); });
  } else { items.forEach(function (el) { el.classList.add('in'); }); }

  // Smooth page transition on internal navigation
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reduce) {
    d.addEventListener('click', function (e) {
      var a = e.target.closest('a');
      if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
      if (a.target || a.hasAttribute('download') || a.origin !== location.origin) return;
      if (a.pathname === location.pathname && a.hash) return;
      if (a.pathname.indexOf('/admin') === 0) return;
      e.preventDefault();
      d.body.classList.add('leaving');
      setTimeout(function () { location.href = a.href; }, 180);
    });
    window.addEventListener('pageshow', function (e) { if (e.persisted) d.body.classList.remove('leaving'); });
  }
})();
