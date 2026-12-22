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
    line('p', t('Local estimate for one sample entry · ' + total + ' / ' + budget + ' listing characters (' + full + ' before limits).', 'تقدير محلي لإدراج مهارة واحدة بحدّ افتراضي. ' + total + ' من ' + budget + ' محرفًا في القائمة (' + full + ' قبل تطبيق الحد).'));
    line('p', t('Description: ' + listed.length + ' of ' + characters.length + ' characters listed. The total includes the name and separators.', 'أُدرج من الوصف ' + listed.length + ' من أصل ' + characters.length + ' محرفًا. يشمل الإجمالي الاسم والفواصل.'));
    line('pre', '- ' + name + ': ' + listed.join(''), 'ltr');
    line('p', t('This example sets a total budget with no separate description cap. A client may list or load the skill differently.', 'يفترض المثال ميزانية إجمالية بلا حدّ مستقل للوصف. قد يختلف ما يعرضه التطبيق أو يحمّله.'));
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
})();
