(() => {
  'use strict';
  const byId = (id) => document.getElementById(id);
  const ar = document.documentElement.lang === 'ar';
  const t = (en, arabic) => ar ? arabic : en;
  const sample = byId('db-sample');
  const input = byId('db-input');
  const output = byId('db-output');
  const run = byId('db-run');
  const quote = byId('db-quote');
  const samples = {
    quotes: {name:'moon-sort', description:'Sort samples: compare moon rocks by color.', budget:38},
    fit: {name:'star-log', description:'Log synthetic star sightings.', budget:52},
    tight: {name:'orbit-note', description:'Compare fictional orbits by radius and tag every training record.', budget:35}
  };
  let quoted = false;

  function preview() {
    const {name, description} = samples[sample.value];
    const scalar = quoted ? JSON.stringify(description) : description;
    input.textContent = ['---', 'name: ' + name, 'description: ' + scalar, '---'].join('\n');
  }

  function line(tag, text, dir) {
    const element = document.createElement(tag);
    element.textContent = text;
    if (dir) element.dir = dir;
    output.append(element);
  }

  function inspect() {
    const {name, description, budget} = samples[sample.value];
    output.replaceChildren();
    // The lab exercises this plain-scalar rule on authored fixtures.
    if (!quoted && /:\s/.test(description)) {
      line('p', t('Lint finding · A colon followed by a space needs quotes in this description.', 'ملاحظة فحص · يجب وضع هذا الوصف بين علامتَي اقتباس لأن بعد النقطتين مسافة.'));
      line('p', t('Excluded from the listing estimate. Quote the sample to see what fits.', 'استُبعدت العيّنة من تقدير الإدراج. ضع الوصف بين علامتَي اقتباس لترى ما تتّسع له القائمة.'));
      quote.hidden = false;
      return;
    }

    const characters = Array.from(description);
    const overhead = name.length + 5;
    const listed = characters.slice(0, budget - overhead);
    const full = overhead + characters.length;
    const total = overhead + listed.length;
    const fit = listed.length === characters.length;
    line('p', t('No lint findings in this sample. ' + (fit ? 'Included.' : 'Truncated.'), 'لا ملاحظات فحص في هذه العيّنة. ' + (fit ? 'أُدرج الوصف كاملًا.' : 'اقتُطع جزء من الوصف.')));
    line('p', t('UNPROVEN · Synthetic override for one entry: ' + total + ' / ' + budget + ' listing characters (' + full + ' before limits).', 'UNPROVEN · حدّ اصطناعي مخصّص لإدراج مهارة واحدة. ' + total + ' من ' + budget + ' محرفًا في القائمة (' + full + ' قبل تطبيق الحد).'));
    line('p', t('Description: ' + listed.length + ' of ' + characters.length + ' characters listed. The total includes the name and separators.', 'أُدرج من الوصف ' + listed.length + ' من أصل ' + characters.length + ' محرفًا. يشمل الإجمالي الاسم والفواصل.'));
    line('pre', '- ' + name + ': ' + listed.join(''), 'ltr');
    line('p', t('This models one entry with an explicit character budget and no per-entry cap. It does not predict live loading.', 'تحاكي التجربة إدراج مهارة واحدة بميزانية محارف محددة ومن دون حد مستقل للوصف. ولا تتنبأ بالتحميل الفعلي.'));
  }

  sample.addEventListener('change', () => {
    quoted = false;
    quote.hidden = true;
    output.replaceChildren();
    preview();
    line('p', t('Sample ready. Run it to see the result.', 'العيّنة جاهزة. افحصها لعرض النتيجة.'));
  });
  run.addEventListener('click', inspect);
  quote.addEventListener('click', () => {
    quoted = true;
    preview();
    run.focus();
    quote.hidden = true;
    inspect();
  });
  preview();
  run.disabled = false;
  line('p', t('Run the sample to check its description and see how it would be listed.', 'افحص وصف العيّنة لترى كيف سيظهر في القائمة التقديرية.'));

  if (!('IntersectionObserver' in window)) return;
  const hero = byId('db-meter');
  const counter = hero.querySelector('[data-db-counter]');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const value = Number(counter.textContent);
  let visible = false;
  let elapsed = 0;
  let last;
  let frame;
  function step(now) {
    if (last !== undefined) elapsed += now - last;
    last = now;
    const progress = Math.min(elapsed / 680, 1);
    counter.textContent = Math.round(value * (1 - (1 - progress) ** 3));
    if (progress < 1) frame = requestAnimationFrame(step);
  }
  function sync() {
    const active = visible && !document.hidden && !motion.matches;
    hero.classList.toggle('db-motion', !motion.matches);
    hero.classList.toggle('db-in-view', active);
    cancelAnimationFrame(frame);
    last = undefined;
    if (motion.matches) {
      counter.textContent = value;
      elapsed = 680;
    } else if (active && elapsed < 680) {
      frame = requestAnimationFrame(step);
    }
  }
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    sync();
  }).observe(hero);
  motion.addEventListener('change', sync);
  document.addEventListener('visibilitychange', () => {
    document.documentElement.classList.toggle('db-document-hidden', document.hidden);
    sync();
  });

  const reveals = new IntersectionObserver(entries => {
    entries.forEach(({target, isIntersecting}) => {
      target.classList.toggle('db-visible', isIntersecting);
    });
  });
  document.querySelectorAll('.mk-rv, .mk-hi').forEach(el => reveals.observe(el));
  // The shared feature kit mounts its marquee on DOMContentLoaded.
  document.addEventListener('DOMContentLoaded', () => {
    const marquee = document.querySelector('.mkf-marquee');
    if (marquee) reveals.observe(marquee);
  });
})();
