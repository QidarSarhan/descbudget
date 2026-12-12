(() => {
  'use strict';
  const game = document.querySelector('.db-arcade');
  if (!game) return;
  const dialog = game.closest('dialog');
  const opener = document.querySelector('[data-play-open]');
  const locales = {
    "en": {
      "rounds": [
        {
          "prompt": "Fit the listing within 66 characters. Keep \"invoice totals\" and \"tax mismatch\".",
          "snippet": "name: invoice-check\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Review invoice totals and flag a tax mismatch. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Review invoice totals and flag tax errors.",
              "correct": false,
              "feedback": "This fits the budget but drops \"tax mismatch\". Keep both exact phrases."
            },
            {
              "text": "Review invoice totals and flag a tax mismatch.",
              "correct": true,
              "feedback": "Both exact phrases remain and the listing uses 64 of 66 characters."
            },
            {
              "text": "Use this skill to review invoice totals and flag a tax mismatch.",
              "correct": false,
              "feedback": "Both phrases survive, but the listing is 82 characters, over the 66-character budget."
            }
          ]
        },
        {
          "prompt": "Fit the listing within 68 characters. Keep \"schema migration\" and \"lock timeout\".",
          "snippet": "name: migration-audit\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Review schema migration for lock timeout risk. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Review schema migration for slow queries.",
              "correct": false,
              "feedback": "This fits the budget but drops \"lock timeout\". Keep both exact phrases."
            },
            {
              "text": "Use this skill to review schema migration for lock timeout risk.",
              "correct": false,
              "feedback": "Both phrases survive, but the listing is 84 characters, over the 68-character budget."
            },
            {
              "text": "Review schema migration for lock timeout risk.",
              "correct": true,
              "feedback": "Both exact phrases remain and the listing uses 66 of 68 characters."
            }
          ]
        },
        {
          "prompt": "Fit the listing within 61 characters. Keep \"API token\" and \"secret rotation\".",
          "snippet": "name: token-review\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Check API token scope and secret rotation. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Check API token scope and secret rotation.",
              "correct": true,
              "feedback": "Both exact phrases remain and the listing uses 59 of 61 characters."
            },
            {
              "text": "Check API token scope and access rules.",
              "correct": false,
              "feedback": "This fits the budget but drops \"secret rotation\". Keep both exact phrases."
            },
            {
              "text": "Use this skill to check API token scope and secret rotation.",
              "correct": false,
              "feedback": "Both phrases survive, but the listing is 77 characters, over the 61-character budget."
            }
          ]
        },
        {
          "prompt": "Fit the listing within 60 characters. Keep \"CSV import\" and \"balance check\".",
          "snippet": "name: csv-balance\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Review CSV import and run a balance check. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Review CSV import and check headers.",
              "correct": false,
              "feedback": "This fits the budget but drops \"balance check\". Keep both exact phrases."
            },
            {
              "text": "Use this skill to review CSV import and run a balance check.",
              "correct": false,
              "feedback": "Both phrases survive, but the listing is 76 characters, over the 60-character budget."
            },
            {
              "text": "Review CSV import and run a balance check.",
              "correct": true,
              "feedback": "Both exact phrases remain and the listing uses 58 of 60 characters."
            }
          ]
        },
        {
          "prompt": "Fit the listing within 71 characters. Keep \"webhook signature\" and \"duplicate event\".",
          "snippet": "name: webhook-review\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Verify webhook signature and flag duplicate event. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Verify webhook signature and flag retries.",
              "correct": false,
              "feedback": "This fits the budget but drops \"duplicate event\". Keep both exact phrases."
            },
            {
              "text": "Verify webhook signature and flag duplicate event.",
              "correct": true,
              "feedback": "Both exact phrases remain and the listing uses 69 of 71 characters."
            },
            {
              "text": "Use this skill to verify webhook signature and flag duplicate event.",
              "correct": false,
              "feedback": "Both phrases survive, but the listing is 87 characters, over the 71-character budget."
            }
          ]
        },
        {
          "prompt": "Fit the listing within 66 characters. Keep \"OpenAPI diff\" and \"breaking change\".",
          "snippet": "name: contract-check\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Review OpenAPI diff for breaking change risk. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Review OpenAPI diff for breaking change risk.",
              "correct": true,
              "feedback": "Both exact phrases remain and the listing uses 64 of 66 characters."
            },
            {
              "text": "Review OpenAPI diff for compatibility.",
              "correct": false,
              "feedback": "This fits the budget but drops \"breaking change\". Keep both exact phrases."
            },
            {
              "text": "Use this skill to review OpenAPI diff for breaking change risk.",
              "correct": false,
              "feedback": "Both phrases survive, but the listing is 82 characters, over the 66-character budget."
            }
          ]
        }
      ],
      "labels": [
        "DescBudget Arcade",
        "Back to DescBudget",
        "Start round",
        "Pause",
        "Resume",
        "Next edit",
        "Play again",
        "Time left",
        "Correct edits",
        "Paused. Resume when ready.",
        "Round complete.",
        "All edits reviewed. You can wait for the round clock or finish now.",
        "Finish round",
        "Synthetic exercise. The 75-second clock is a game rule. Scores stay on this page."
      ]
    },
    "ar": {
      "rounds": [
        {
          "prompt": "اختصر الإدراج إلى 66 محرفًا أو أقل. أبقِ عبارتي «invoice totals» و«tax mismatch» كما هما.",
          "snippet": "name: invoice-check\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Review invoice totals and flag a tax mismatch. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Review invoice totals and flag tax errors.",
              "correct": false,
              "feedback": "يقع هذا الخيار ضمن الحد، لكنه يحذف عبارة «tax mismatch». أبقِ العبارتين كما هما."
            },
            {
              "text": "Review invoice totals and flag a tax mismatch.",
              "correct": true,
              "feedback": "بقيت العبارتان كما هما، وطول الإدراج 64 محرفًا من أصل 66."
            },
            {
              "text": "Use this skill to review invoice totals and flag a tax mismatch.",
              "correct": false,
              "feedback": "العبارتان موجودتان، لكن طول الإدراج 82 محرفًا، وهو يتجاوز الحد البالغ 66 محرفًا."
            }
          ]
        },
        {
          "prompt": "اختصر الإدراج إلى 68 محرفًا أو أقل. أبقِ عبارتي «schema migration» و«lock timeout» كما هما.",
          "snippet": "name: migration-audit\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Review schema migration for lock timeout risk. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Review schema migration for slow queries.",
              "correct": false,
              "feedback": "يقع هذا الخيار ضمن الحد، لكنه يحذف عبارة «lock timeout». أبقِ العبارتين كما هما."
            },
            {
              "text": "Use this skill to review schema migration for lock timeout risk.",
              "correct": false,
              "feedback": "العبارتان موجودتان، لكن طول الإدراج 84 محرفًا، وهو يتجاوز الحد البالغ 68 محرفًا."
            },
            {
              "text": "Review schema migration for lock timeout risk.",
              "correct": true,
              "feedback": "بقيت العبارتان كما هما، وطول الإدراج 66 محرفًا من أصل 68."
            }
          ]
        },
        {
          "prompt": "اختصر الإدراج إلى 61 محرفًا أو أقل. أبقِ عبارتي «API token» و«secret rotation» كما هما.",
          "snippet": "name: token-review\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Check API token scope and secret rotation. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Check API token scope and secret rotation.",
              "correct": true,
              "feedback": "بقيت العبارتان كما هما، وطول الإدراج 59 محرفًا من أصل 61."
            },
            {
              "text": "Check API token scope and access rules.",
              "correct": false,
              "feedback": "يقع هذا الخيار ضمن الحد، لكنه يحذف عبارة «secret rotation». أبقِ العبارتين كما هما."
            },
            {
              "text": "Use this skill to check API token scope and secret rotation.",
              "correct": false,
              "feedback": "العبارتان موجودتان، لكن طول الإدراج 77 محرفًا، وهو يتجاوز الحد البالغ 61 محرفًا."
            }
          ]
        },
        {
          "prompt": "اختصر الإدراج إلى 60 محرفًا أو أقل. أبقِ عبارتي «CSV import» و«balance check» كما هما.",
          "snippet": "name: csv-balance\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Review CSV import and run a balance check. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Review CSV import and check headers.",
              "correct": false,
              "feedback": "يقع هذا الخيار ضمن الحد، لكنه يحذف عبارة «balance check». أبقِ العبارتين كما هما."
            },
            {
              "text": "Use this skill to review CSV import and run a balance check.",
              "correct": false,
              "feedback": "العبارتان موجودتان، لكن طول الإدراج 76 محرفًا، وهو يتجاوز الحد البالغ 60 محرفًا."
            },
            {
              "text": "Review CSV import and run a balance check.",
              "correct": true,
              "feedback": "بقيت العبارتان كما هما، وطول الإدراج 58 محرفًا من أصل 60."
            }
          ]
        },
        {
          "prompt": "اختصر الإدراج إلى 71 محرفًا أو أقل. أبقِ عبارتي «webhook signature» و«duplicate event» كما هما.",
          "snippet": "name: webhook-review\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Verify webhook signature and flag duplicate event. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Verify webhook signature and flag retries.",
              "correct": false,
              "feedback": "يقع هذا الخيار ضمن الحد، لكنه يحذف عبارة «duplicate event». أبقِ العبارتين كما هما."
            },
            {
              "text": "Verify webhook signature and flag duplicate event.",
              "correct": true,
              "feedback": "بقيت العبارتان كما هما، وطول الإدراج 69 محرفًا من أصل 71."
            },
            {
              "text": "Use this skill to verify webhook signature and flag duplicate event.",
              "correct": false,
              "feedback": "العبارتان موجودتان، لكن طول الإدراج 87 محرفًا، وهو يتجاوز الحد البالغ 71 محرفًا."
            }
          ]
        },
        {
          "prompt": "اختصر الإدراج إلى 66 محرفًا أو أقل. أبقِ عبارتي «OpenAPI diff» و«breaking change» كما هما.",
          "snippet": "name: contract-check\ndescription: >-\n  Use this skill whenever you need a detailed walkthrough of the following task: Review OpenAPI diff for breaking change risk. It can guide you from the initial review through the final follow-up.",
          "options": [
            {
              "text": "Review OpenAPI diff for breaking change risk.",
              "correct": true,
              "feedback": "بقيت العبارتان كما هما، وطول الإدراج 64 محرفًا من أصل 66."
            },
            {
              "text": "Review OpenAPI diff for compatibility.",
              "correct": false,
              "feedback": "يقع هذا الخيار ضمن الحد، لكنه يحذف عبارة «breaking change». أبقِ العبارتين كما هما."
            },
            {
              "text": "Use this skill to review OpenAPI diff for breaking change risk.",
              "correct": false,
              "feedback": "العبارتان موجودتان، لكن طول الإدراج 82 محرفًا، وهو يتجاوز الحد البالغ 66 محرفًا."
            }
          ]
        }
      ],
      "labels": [
        "أركيد DescBudget",
        "العودة إلى DescBudget",
        "ابدأ الجولة",
        "أوقف مؤقتًا",
        "تابع الجولة",
        "الوصف التالي",
        "العب مجددًا",
        "الوقت المتبقي",
        "الخيارات الصحيحة",
        "الجولة متوقفة مؤقتًا. تابع متى شئت.",
        "انتهت الجولة.",
        "راجعت كل الأوصاف. يمكنك انتظار انتهاء الوقت أو إنهاء الجولة الآن.",
        "أنه الجولة",
        "تمرين اصطناعي. مدة الجولة ٧٥ ثانية وفق قواعد اللعبة. تبقى النتيجة على هذه الصفحة."
      ]
    }
  };
  const { rounds, labels } = locales[document.documentElement.lang];

  const get = id => game.querySelector(`#arcade-${id}`);
  const start = get('start');
  const pause = get('pause');
  const next = get('next');
  const board = get('board');
  const choices = get('choices');
  const prompt = get('prompt');
  const snippet = get('snippet');
  const feedback = get('feedback');
  const status = get('status');
  let index = 0;
  let score = 0;
  let remaining = 75000;
  let deadline = 0;
  let timer;
  let state = 'ready';
  let answered = false;

  function displayClock() {
    get('time').textContent = Math.ceil(remaining / 1000);
  }

  function finish() {
    clearInterval(timer);
    state = 'finished';
    board.hidden = true;
    pause.hidden = true;
    start.hidden = false;
    start.textContent = labels[6];
    status.textContent = labels[11];
    start.focus();
  }

  function tick() {
    remaining = Math.max(0, deadline - performance.now());
    displayClock();
    if (!remaining) finish();
  }

  function renderQuestion() {
    answered = false;
    feedback.textContent = '';
    choices.replaceChildren();
    next.hidden = true;
    if (index === rounds.length) {
      snippet.hidden = true;
      prompt.textContent = labels[12];
      next.textContent = labels[13];
      next.hidden = false;
      next.focus();
      return;
    }
    const round = rounds[index];
    prompt.textContent = round.prompt;
    snippet.hidden = false;
    snippet.textContent = round.snippet;
    for (const choice of round.options) {
      const button = document.createElement('button');
      button.type = 'button';
      button.lang = 'en';
      button.dir = 'ltr';
      button.textContent = choice.text;
      button.addEventListener('click', () => {
        if (state !== 'playing' || answered) return;
        tick();
        if (state !== 'playing') return;
        answered = true;
        if (choice.correct) score += 1;
        get('score').textContent = score;
        feedback.textContent = choice.feedback;
        button.dataset.picked = '';
        choices.querySelectorAll('button').forEach(option => { option.disabled = true; });
        next.textContent = labels[5];
        next.hidden = false;
        next.focus();
      });
      choices.append(button);
    }
    prompt.focus();
  }

  function resume() {
    state = 'playing';
    pause.textContent = labels[3];
    status.textContent = '';
    board.hidden = false;
    deadline = performance.now() + remaining;
    timer = setInterval(tick, 125);
  }

  function suspend(moveFocus = true) {
    if (state !== 'playing') return;
    tick();
    if (state !== 'playing') return;
    clearInterval(timer);
    state = 'paused';
    pause.textContent = labels[4];
    board.hidden = true;
    status.textContent = labels[10];
    if (moveFocus) pause.focus();
  }

  start.addEventListener('click', () => {
    remaining = 75000;
    index = 0;
    score = 0;
    get('score').textContent = score;
    displayClock();
    start.hidden = true;
    pause.hidden = false;
    resume();
    renderQuestion();
  });
  pause.addEventListener('click', () => {
    if (state === 'playing') suspend();
    else if (state === 'paused') {
      resume();
      (next.hidden ? prompt : next).focus();
    }
  });
  next.addEventListener('click', () => {
    if (state !== 'playing') return;
    if (index === rounds.length) finish();
    else {
      index += 1;
      renderQuestion();
    }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) suspend(false);
  });

  if (dialog && opener && typeof dialog.showModal === 'function') {
    opener.hidden = false;
    opener.addEventListener('click', () => {
      dialog.showModal();
      start.focus();
    });
    dialog.querySelector('.play-close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      clearInterval(timer);
      state = 'ready';
      remaining = 75000;
      displayClock();
      get('score').textContent = '0';
      status.textContent = '';
      board.hidden = true;
      pause.hidden = true;
      start.hidden = false;
      start.textContent = labels[2];
      opener.focus();
    });
  }
})();
