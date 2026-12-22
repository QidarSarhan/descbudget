(() => {
  'use strict';
  const panel = document.getElementById('db-meter');
  const cells = [...panel.querySelectorAll('.proof-row i')];
  const counter = panel.querySelector('[data-db-counter]');
  const limit = Number(counter.textContent);
  const control = panel.querySelector('button');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let frame, start, typed = cells.length;

  function fill(next) {
    cells[typed]?.classList.remove('cursor');
    while (typed < next) cells[typed++].classList.remove('blank');
    cells[typed]?.classList.add('cursor');
    counter.textContent = Math.min(typed, limit);
  }

  function tick(now) {
    start ??= now;
    const elapsed = now - start;
    // Leave the cursor at the first excluded character for a short beat.
    const inside = Math.floor(elapsed / 31);
    const outside = Math.floor((elapsed - limit * 31 - 420) / 31);
    fill(Math.min(inside, limit) + Math.max(0, Math.min(outside, cells.length - limit)));
    if (typed < cells.length) frame = requestAnimationFrame(tick);
    else finish();
  }

  function label(state) {
    control.title = control.dataset[state];
    control.setAttribute('aria-label', control.title);
    panel.classList.toggle('typing', state === 'finish');
  }

  function finish() {
    cancelAnimationFrame(frame);
    fill(cells.length);
    label('replay');
    control.hidden = reduced.matches;
  }

  function play() {
    if (reduced.matches) return;
    start = null;
    typed = 0;
    for (const cell of cells) cell.classList.add('blank');
    fill(0);
    label('finish');
    frame = requestAnimationFrame(tick);
  }

  control.addEventListener('click', () => typed === cells.length ? play() : finish());
  reduced.addEventListener('change', finish);
  document.addEventListener('visibilitychange', () => { if (document.hidden) finish(); });
  finish();
  if ('IntersectionObserver' in window && !reduced.matches) {
    const observer = new IntersectionObserver(entries => {
      if (entries[0].isIntersecting) {
        observer.disconnect();
        if (!document.hidden && typed === cells.length) play();
      }
    }, {threshold: 0.25});
    observer.observe(panel);
  }
})();
