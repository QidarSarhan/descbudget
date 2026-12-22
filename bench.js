(() => {
  const description = document.getElementById('description');
  const context = document.getElementById('context');
  const limit = document.getElementById('limit');
  const gauge = document.getElementById('bench-gauge');
  const key = document.getElementById('bench-key');
  const readout = document.getElementById('bench-readout');
  const count = document.getElementById('bench-count');
  const summary = document.getElementById('bench-summary');
  const windowNote = document.getElementById('window-note');
  const format = new Intl.NumberFormat(document.documentElement.lang, { numberingSystem: 'latn' });

  function write(template, values) {
    summary.replaceChildren();
    for (const part of template.split(/(\{\w+\})/)) {
      const key = part.slice(1, -1);
      if (!Object.hasOwn(values, key)) {
        summary.append(part);
        continue;
      }
      const number = document.createElement('bdi');
      number.dir = 'ltr';
      number.textContent = format.format(values[key]);
      summary.append(number);
    }
  }

  function update() {
    const length = [...description.value].length;
    count.textContent = format.format(length);
    const valid = [context, limit].every(input =>
      input.validity.valid && Number.isSafeInteger(input.valueAsNumber)
    );
    if (!valid) {
      gauge.hidden = true;
      key.hidden = true;
      windowNote.hidden = true;
      write(readout.dataset.invalid, {});
      return;
    }

    const windowSize = context.valueAsNumber;
    const cutoff = Math.min(windowSize, limit.valueAsNumber);
    const scale = Math.max(windowSize, length);
    const fits = Math.min(length, cutoff);
    const over = length - fits;
    gauge.style.setProperty('--fit', (fits / scale) * 100 + '%');
    gauge.style.setProperty('--over', (over / scale) * 100 + '%');
    gauge.style.setProperty('--cut', (cutoff / scale) * 100 + '%');
    gauge.hidden = false;
    key.hidden = false;
    windowNote.hidden = limit.valueAsNumber <= windowSize;
    write(over ? readout.dataset.over : readout.dataset.fits, { fits, over, cutoff });
  }

  for (const input of [description, context, limit]) input.addEventListener('input', update);
  update();
  document.getElementById('bench-controls').disabled = false;
})();
