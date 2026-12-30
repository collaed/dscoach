// Tab bars: fade the edge that has more tabs, and keep the active tab in view.
(function () {
  function update(bar) {
    var max = bar.scrollWidth - bar.clientWidth;
    bar.classList.toggle('can-scroll-start', bar.scrollLeft > 4);
    bar.classList.toggle('can-scroll-end', max > 4 && bar.scrollLeft < max - 4);
  }
  document.querySelectorAll('.tabs').forEach(function (bar) {
    update(bar);
    bar.addEventListener('scroll', function () { update(bar); }, { passive: true });
    window.addEventListener('resize', function () { update(bar); });
    bar.addEventListener('click', function (e) {
      var tab = e.target.closest('.tab');
      if (tab) tab.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' });
    });
    var active = bar.querySelector('.tab.active');
    if (active) bar.scrollLeft = Math.max(0, active.offsetLeft - 24);
  });
})();
