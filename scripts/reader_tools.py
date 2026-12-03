"""Static reading tools. Include CSS and deferred JS once on every page.

home_fragment(): recent history panel for the home page.
saved_fragment(): local history, notes export, and vocabulary overview for /saved/.
learning_fragment(): full body for /learn/.
word_save_control(): place inside the existing poetry word-meaning panel.
"""
import html

CSS = r"""
.reader-tools{margin:1.5rem 0}.reader-tools .card{margin:.6rem 0}
.reader-tools h2,.reader-tools h3{margin:.25rem 0 .8rem;line-height:1.35}
.reader-tools ul{padding-inline-start:1.35rem}
.reader-tools .rt-actions{display:flex;flex-wrap:wrap;gap:.65rem;align-items:center}
.reader-tools button,.rt-word-save button{min-height:44px}
.reader-tools .rt-history a{overflow-wrap:anywhere}
.reader-tools [data-rt-excerpts] blockquote{font:inherit;margin:.5rem 0;white-space:pre-wrap;overflow-wrap:anywhere}
.reader-tools .rt-paths{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:.65rem}
.rt-save-excerpt{margin:1rem 0;clear:both}
.rt-save-excerpt small{display:block}
.rt-save-excerpt button{min-height:44px}
.reader-tools .rt-history li{margin:.25rem 0}
.reader-tools .rt-meta,.rt-word-save .muted{font-size:.86rem}
.reader-tools .rt-quiz{overflow-wrap:anywhere}
.reader-tools .rt-quiz fieldset{margin:.8rem 0;padding:.65rem .8rem;border:1px solid var(--line);border-radius:10px;min-inline-size:0}
.reader-tools .rt-quiz legend{font-weight:650;padding:0 .2rem}
.reader-tools .rt-choice{display:flex;gap:.65rem;align-items:center;min-height:40px;cursor:pointer}
.reader-tools .rt-choice input{width:auto;margin:0;flex:0 0 auto;accent-color:var(--accent)}
.reader-tools .rt-feedback{padding:.45rem .7rem;border-inline-start:3px solid var(--accent);margin:.5rem 0}
.reader-tools .rt-feedback[data-correct=false]{border-inline-start-style:dashed}
.reader-tools .rt-quiz [disabled]{opacity:.75}
.reader-tools .rt-vocab form{margin:.65rem 0}
.reader-tools .rt-review-prompt{font-size:clamp(1.3rem,3.5vw,1.75rem);margin:.4rem 0}
.reader-tools [data-rt-wordlist]{list-style:none;padding:0}
.reader-tools [data-rt-wordlist] li{margin:.4rem 0;border-bottom:1px solid var(--line);padding:.35rem 0}
.reader-tools [data-rt-wordlist] li button{margin-inline-start:auto}
.reader-tools [data-rt-status]:empty,.rt-word-save [data-rt-word-status]:empty{display:none}
.rt-word-save{margin-top:.6rem;clear:both}.rt-word-save button{width:100%;font-size:.9rem;padding:5px 8px}
.rt-word-save [data-rt-word-status]{margin:.25rem 0 0}
"""

JS = r"""
(() => {
'use strict';
const $ = (selector, parent = document) => parent.querySelector(selector);
const $$ = (selector, parent = document) => [...parent.querySelectorAll(selector)];
const path = location.pathname;
const day = 86400000;
const historyKey = 'air-reading-history-v1';
const vocabKey = 'air-vocabulary-v1';
const excerptKey = 'air-reading-excerpts-v1';
const itemPath = /^\/(?:poetry\/[a-z0-9-]+(?:\/[a-z0-9-]+)?|ideas\/[a-z0-9-]+(?:\/[a-z0-9-]+)?|authors\/[a-z0-9-]+)\/$/;
const read = (key, fallback) => {
  try { const raw = localStorage.getItem(key); return raw === null ? fallback : JSON.parse(raw); }
  catch { return fallback; }
};
const write = (key, value) => {
  try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; }
};
const rawObject = key => {
  const value = read(key, {});
  return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
};
const list = key => {
  const value = read(key, []);
  return Array.isArray(value) ? value : [];
};
const history = () => list(historyKey).filter(x => x && itemPath.test(x.path) && typeof x.title === 'string');
const excerpts = () => list(excerptKey).filter(x => x && itemPath.test(x.path) &&
  typeof x.id === 'string' && typeof x.title === 'string' && typeof x.text === 'string');
const vocabulary = () => list(vocabKey).filter(x =>
  x && typeof x.word === 'string' && typeof x.id === 'string' &&
  typeof x.roman === 'string' && typeof x.meaning === 'string' && Number.isFinite(x.due)
);
const el = (tag, content, cls) => {
  const node = document.createElement(tag);
  if (content !== undefined) node.textContent = content;
  if (cls) node.className = cls;
  return node;
};
const link = (href, title) => {
  const node = el('a', title);
  node.href = href;
  return node;
};
const button = (label, action) => {
  const node = el('button', label);
  node.type = 'button';
  node.addEventListener('click', action);
  return node;
};
const wordLink = '/learn/#vocab';
function renderHistory() {
  const entries = history();
  $$('[data-rt-history]').forEach(node => {
    node.replaceChildren();
    if (!entries.length) {
      node.append(el('p', 'No recent entries yet. Open a poem or article to start.', 'muted'));
      return;
    }
    const n = Number(node.dataset.rtHistory) || 8;
    const items = el('ul');
    entries.slice(0, n).forEach(item => {
      const li = el('li');
      const y = Math.max(0, Math.min(100000, Math.round(Number(item.scroll) || 0)));
      li.append(link(item.path + (y > 150 ? '?resume=1#air-resume' : ''), item.title));
      if (y > 150) li.append(el('span', ' · Resume', 'muted rt-meta'));
      items.append(li);
    });
    node.append(items);
  });
}
if (itemPath.test(path) && $('main h1')) {
  const old = history().find(x => x.path === path);
  const title = $('main h1').textContent.trim();
  const remembered = Number(old && old.scroll) || 0;
  const saveReading = (scroll = 0) => {
    const item = {path, title: title.slice(0, 240), scroll, updatedAt: new Date().toISOString()};
    write(historyKey, [item, ...history().filter(x => x.path !== path)].slice(0, 30));
  };
  saveReading(remembered);
  if (new URLSearchParams(location.search).get('resume') === '1' && remembered > 150) {
    const resume = () => requestAnimationFrame(() => scrollTo(0, remembered));
    if (document.readyState === 'complete') resume();
    else addEventListener('load', resume, {once:true});
  }
  let timer, changed = false;
  addEventListener('scroll', () => {
    changed = true; clearTimeout(timer);
    timer = setTimeout(() => saveReading(Math.round(scrollY)), 400);
  }, {passive:true});
  addEventListener('pagehide', () => { if (changed) saveReading(Math.round(scrollY)); });
}
renderHistory();
$$('[data-rt-clear-history]').forEach(node => node.addEventListener('click', () => {
  if (!confirm('Clear your recent reading history on this browser? Saved items and notes will stay.')) return;
  if (write(historyKey, [])) renderHistory();
  else $('[data-rt-status]').textContent = 'Reading history could not be changed on this browser.';
}));
$$('[data-rt-export]').forEach(node => node.addEventListener('click', () => {
  const data = {version:1, exportedAt:new Date().toISOString(), bookmarks:rawObject('air-saved'),
    notes:rawObject('air-notes'), history:history(), vocabulary:vocabulary(), excerpts:excerpts()};
  const blob = new Blob([JSON.stringify(data, null, 2)], {type:'application/json'});
  const url = URL.createObjectURL(blob);
  const a = link(url, '');
  a.download = 'airarchives-reading-' + new Date().toISOString().slice(0,10) + '.json';
  a.hidden = true;
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
  const status = $('[data-rt-status]');
  if (status) status.textContent = 'Reading data export requested.';
}));
function renderExcerpts() {
  const node = $('[data-rt-excerpts]');
  if (!node) return;
  node.replaceChildren();
  if (!excerpts().length) {
    node.append(el('p', 'No saved passages yet. Select a passage from a poem or article to keep it here.', 'muted'));
    return;
  }
  for (const item of excerpts()) {
    const section = el('article', undefined, 'card');
    section.append(link(item.path, item.title), el('blockquote', item.text),
      button('Remove passage', () => {
        if (write(excerptKey, excerpts().filter(x => x.id !== item.id))) renderExcerpts();
        else section.append(el('p','This browser could not remove the passage.'));
      }));
    node.append(section);
  }
}
renderExcerpts();
if (itemPath.test(path) && $('main h1') && $('#save-entry')) {
  const article = $('main article') || $('main blockquote');
  const anchor = $('#save-entry');
  if (article && !article.closest('.meaning')) {
    const holder = el('div', undefined, 'rt-save-excerpt');
    const hindi = document.documentElement.lang === 'hi';
    const status = el('small', '');
    status.setAttribute('role', 'status');
    let selection = '';
    const capture = () => {
      const active = window.getSelection();
      if (!active || active.isCollapsed || !active.rangeCount) return false;
      const range = active.getRangeAt(0);
      const common = range.commonAncestorContainer;
      const parent = common.nodeType === Node.ELEMENT_NODE ? common : common.parentElement;
      if (!parent?.closest('main article, main blockquote')) return false;
      selection = active.toString().trim().slice(0, 500);
      return !!selection;
    };
    const saveExcerpt = button(hindi ? 'चुना हुआ अंश सहेजें' : 'Save selected passage', () => {
      capture();
      if (!selection) { status.textContent = hindi ? 'पहले पाठ में कोई अंश चुनें।' : 'Select a passage first.'; return; }
      const title = $('main h1').textContent.trim();
      const id = JSON.stringify([path, selection]);
      const items = excerpts();
      if (items.some(item => item.id === id)) {
        status.textContent = hindi ? 'यह अंश पहले से सहेजा गया है।' : 'This passage is already saved.';
      } else if (items.length >= 300) {
        status.textContent = hindi ? 'अधिकतम 300 अंश सहेजे जा सकते हैं।' : 'The 300-passage limit is reached.';
      } else if (write(excerptKey, [{id, path, title, text:selection}, ...items])) {
        status.replaceChildren(link('/saved/#passages', hindi ? 'अंश सहेजा गया →' : 'Passage saved →'));
        saveExcerpt.disabled = true;
        selection = '';
        window.getSelection()?.removeAllRanges();
      } else status.textContent = hindi ? 'अंश सहेजा नहीं जा सका।' : 'This browser could not save the passage.';
    });
    saveExcerpt.disabled = true;
    const hint = el('small', hindi ? 'कविता या लेख से 500 अक्षरों तक चुनें।' : 'Select up to 500 characters from the poem or article.');
    holder.append(saveExcerpt, hint, status);
    article.after(holder);
    document.addEventListener('selectionchange', () => {
      if (capture()) { saveExcerpt.disabled = false; status.replaceChildren(); }
    });
  }
}
function currentWord() {
  const word = $('#surface')?.textContent?.trim();
  const roman = $('#word-spelling')?.textContent?.trim() || '';
  const meaning = $('#meaning-hi')?.textContent?.trim();
  if (!word || !meaning || !itemPath.test(path)) return null;
  const id = JSON.stringify([path, word, roman, meaning]);
  return {id, word, roman, meaning, path, due:Date.now(), stage:0};
}
function updateWordControl(reset = false) {
  const control = $('#save-vocabulary');
  if (!control) return;
  if (reset) $('[data-rt-word-status]').textContent = '';
  const item = currentWord();
  control.disabled = !item;
  control.textContent = item && vocabulary().some(entry => entry.id === item.id)
    ? 'अभ्यास-सूची में है / Saved' : 'अभ्यास के लिए सहेजें';
}
$('#save-vocabulary')?.addEventListener('click', () => {
  const item = currentWord();
  if (!item) return;
  const entries = vocabulary(), status = $('[data-rt-word-status]');
  if (entries.some(entry => entry.id === item.id)) {
    status.replaceChildren(link(wordLink, 'मेरी शब्द-सूची खोलें →'));
    return;
  }
  if (entries.length >= 500) {
    status.textContent = 'सूची में 500 शब्द हैं। नया शब्द जोड़ने से पहले कोई शब्द हटाएँ।';
  } else if (write(vocabKey, [item, ...entries])) {
    status.replaceChildren(link(wordLink, 'सहेजा गया · शब्दों का अभ्यास करें →'));
    updateWordControl();
  } else {
    status.textContent = 'इस ब्राउज़र में शब्द सहेजा नहीं जा सका।';
  }
});
if ($('#save-vocabulary') && $('#surface')) {
  new MutationObserver(() => updateWordControl(true))
    .observe($('#surface'), {childList:true, characterData:true, subtree:true});
}
function renderOverview() {
  const entries = vocabulary();
  const due = entries.filter(x => x.due <= Date.now()).length;
  $$('[data-rt-vocab-count]').forEach(n => {
    n.textContent = entries.length + ' saved · ' + due + ' ready to review';
  });
}
renderOverview();
const review = $('[data-rt-review]');
const wordlist = $('[data-rt-wordlist]');
function renderWordlist() {
  if (!wordlist) return;
  wordlist.replaceChildren();
  for (const card of vocabulary()) {
    const li = el('li', undefined, 'rt-actions');
    const span = el('span', card.word + (card.roman ? ' (' + card.roman + ')' : '') + ' · ' + card.meaning);
    span.lang = 'hi';
    li.append(span, button('Remove', () => {
      if (write(vocabKey, vocabulary().filter(x => x.id !== card.id))) {
        renderOverview(); renderWordlist(); renderReview();
        wordlist.previousElementSibling?.focus?.();
      } else if (review) review.append(el('p','This browser could not remove the word.'));
    }));
    wordlist.append(li);
  }
}
function renderReview() {
  if (!review) return;
  review.replaceChildren();
  const cards = vocabulary().filter(x => x.due <= Date.now()).sort((a,b) => a.due-b.due);
  if (!cards.length) {
    review.append(el('p', vocabulary().length ? 'All caught up. More cards will be available on their next review date.'
      : 'Open a poetry entry, tap a word and save it. It will appear here.', 'muted'));
    return;
  }
  const card = cards[0];
  const prompt = el('p', card.word, 'rt-review-prompt');
  prompt.lang = 'hi';
  review.append(prompt, el('p', card.roman, 'muted'));
  const answer = el('p', card.meaning);
  answer.lang = 'hi';
  if (itemPath.test(card.path)) review.append(link(card.path, 'Open source reading'));
  answer.hidden = true;
  const grading = el('div', undefined, 'rt-actions');
  grading.hidden = true;
  const reveal = button('Reveal Hindi meaning', () => {
    answer.hidden = false; grading.hidden = false; reveal.hidden = true;
    grading.querySelector('button')?.focus();
  });
  const grade = remembered => {
    const stage = remembered ? Math.min(5, Math.max(0, Number(card.stage) || 0) + 1) : 0;
    const due = Date.now() + (remembered ? [0,1,3,7,14,30][stage]*day : 10*60000);
    const updated = vocabulary().map(x => x.id === card.id ? {...x, stage, due} : x);
    if (write(vocabKey, updated)) {
      renderOverview(); renderReview();
      if (review) { review.tabIndex = -1; review.focus(); }
    } else review.append(el('p', 'Review could not be saved on this browser.'));
  };
  grading.append(button('Again in 10 minutes', () => grade(false)), button('Remembered', () => grade(true)));
  review.append(reveal, answer, grading);
}
renderWordlist();
renderReview();
$$('.rt-quiz').forEach(form => {
  const feedback = $('[data-rt-quiz-status]', form);
  const questions = $$('fieldset[data-answer]', form);
  const submit = $('button[type=submit]', form);
  form.addEventListener('submit', e => {
    e.preventDefault();
    if (questions.some(q => !$('input:checked',q))) {
      feedback.textContent = 'Choose an answer for each question.';
      questions.find(q => !$('input:checked',q))?.querySelector('input')?.focus();
      return;
    }
    let score = 0;
    questions.forEach(q => {
      const correct = $('input:checked',q).value === q.dataset.answer;
      const explanation = $('[data-rt-explanation]',q);
      explanation.dataset.correct = String(correct);
      const verdict = $('[data-rt-verdict]', explanation);
      verdict.textContent = (correct ? 'Correct: ' : 'Not quite. Answer: ') + q.dataset.correctLabel + '. ';
      explanation.hidden = false;
      if (correct) score++;
    });
    $$('input',form).forEach(input => input.disabled = true);
    submit.disabled = true;
    feedback.textContent = 'Score: ' + score + ' / ' + questions.length;
    feedback.focus();
  });
  form.addEventListener('reset', () => {
    $$('input',form).forEach(input => input.disabled = false);
    $$('[data-rt-explanation]',form).forEach(x => x.hidden = true);
    submit.disabled = false;
    feedback.textContent = '';
  });
});
})();
"""

def esc(value):
    return html.escape(value, quote=True)


def home_fragment():
    return (
        '<section class="reader-tools card"><h2>Continue reading</h2>'
        '<div class="rt-history" data-rt-history="4"></div>'
        '<p><a href="/saved/">My reading space</a> · <a href="/learn/">Learn and practise</a></p>'
        '</section>'
    )


def saved_fragment():
    return (
        '<section class="reader-tools"><h2>Recent reading</h2>'
        '<div class="rt-history" data-rt-history="30"></div>'
        '<p><button type="button" data-rt-clear-history>Clear reading history</button></p>'
        '<h2 id="passages">Saved passages</h2><div data-rt-excerpts></div>'
        '<h2>My vocabulary</h2><p data-rt-vocab-count></p><p><a href="/learn/#vocab">Review saved words →</a></p>'
        '<h2>Take your reading data with you</h2>'
        '<p>Bookmarks, notes, reading history and vocabulary stay in this browser. The export may contain private notes.</p>'
        '<button type="button" data-rt-export>Export reading data (JSON)</button>'
        '<p role="status" data-rt-status></p></section>'
    )


def word_save_control():
    return (
        '<div class="rt-word-save" lang="hi">'
        '<button type="button" id="save-vocabulary">अभ्यास के लिए सहेजें</button>'
        '<p class="muted" role="status" data-rt-word-status></p></div>'
    )

# Original practice scenarios; each rationale links back to its reference.
FALLACY = ("Stanford Encyclopedia of Philosophy: Fallacies", "https://plato.stanford.edu/entries/fallacies/")
JUDGMENT = ("Tversky & Kahneman (1974), Science (PubMed)", "https://pubmed.ncbi.nlm.nih.gov/17835457/")
LEARNING = ("OpenStax Psychology 2e: Learning", "https://openstax.org/books/psychology-2e/pages/6-summary")
MEMORY = ("OpenStax Psychology 2e: How Memory Functions", "https://openstax.org/books/psychology-2e/pages/8-1-how-memory-functions")
RAWLS = ("Stanford Encyclopedia of Philosophy: Original Position", "https://plato.stanford.edu/entries/original-position/")
SEARLE = ("Stanford Encyclopedia of Philosophy: The Chinese Room Argument", "https://plato.stanford.edu/entries/chinese-room/")

QUIZZES = (
    ("fallacies", "Logical fallacies", (
        ("A speaker suggests reducing a parking subsidy. A critic replies that the speaker wants to ban all cars. Which move is this?",
         ("Affirming the consequent", "Straw man", "Appeal to popularity"), 1,
         "The critic attacks a more extreme claim instead of what was proposed.", FALLACY),
        ("If the heater is on, the indicator is lit. The indicator is lit. Therefore the heater is on. What is the form?",
         ("Modus ponens", "Modus tollens", "Affirming the consequent"), 2,
         "The conclusion reverses an implication. The premises do not exclude other reasons for the light.", FALLACY),
        ("Someone rejects a mathematical proof solely because its author is unpopular. What have they done?",
         ("Attacked the person instead of the argument", "Found a contradiction in the proof", "Supplied a counterexample"), 0,
         "Unpopularity does not invalidate the inference. Criticism of a person's reliability can matter for testimony, but that is not a refutation of a proof.", FALLACY),
    )),
    ("biases", "Cognitive biases", (
        ("After seeing several vivid house-fire reports, a reader assumes fires are more frequent than local data indicate. What is the likely shortcut?",
         ("Anchoring", "Availability", "Representativeness"), 1,
         "The ease of recalling striking examples substitutes for checking actual frequency.", JUDGMENT),
        ("Two shoppers judge the same price differently after being shown different opening bids. Which mechanism fits best?",
         ("Availability", "Classical conditioning", "Anchoring"), 2,
         "An initial numerical reference can pull later estimates toward it.", JUDGMENT),
        ("A job applicant seems like a stereotypical engineer. An observer ignores how few engineers applied when estimating the applicant's job. What pattern is this?",
         ("Representativeness with base-rate neglect", "Conformity", "Anchoring to a stated price"), 0,
         "Similarity to a stereotype is being used instead of combining it with relevant prior frequencies.", JUDGMENT),
    )),
    ("psychology", "Psychology", (
        ("A tone repeatedly precedes food. Later the tone alone elicits salivation. What has happened?",
         ("Positive punishment", "Classical conditioning", "Extinction"), 1,
         "A cue that originally did not trigger salivation becomes predictive of food.", LEARNING),
        ("Fastening a seat belt makes an irritating alarm stop, and the driver buckles up sooner in future. What is this?",
         ("Positive punishment", "Positive reinforcement", "Negative reinforcement"), 2,
         "An unwanted stimulus is removed and the target behaviour becomes more likely.", LEARNING),
        ("After taking in and retaining a route description, you bring it to mind when asked how to get there. Which process is the final step?",
         ("Retrieval", "Storage", "Encoding"), 0,
         "Retrieval makes stored information available. Encoding takes it in, and storage retains it.", MEMORY),
    )),
    ("philosophy", "Philosophy and thought experiments", (
        ("Which information does Rawls's veil of ignorance screen out when parties choose principles of justice?",
         ("All general knowledge of society", "Their own social position and other personal particulars", "The ability to compare principles"), 1,
         "The parties know general facts but cannot design principles to advantage their particular place in society.", RAWLS),
        ("What does Searle intend the Chinese Room to challenge?",
         ("Whether people can learn Chinese", "Whether a machine can output grammatical text", "Whether formal symbol rules alone are sufficient for understanding"), 2,
         "The thought experiment grants successful symbol manipulation but disputes that this alone establishes understanding. Its conclusion is contested.", SEARLE),
        ("A class argues that the whole room might understand even if the rule-following person does not. Which reply is that?",
         ("The systems reply", "The veil of ignorance", "The availability heuristic"), 0,
         "The reply distinguishes an individual component from the wider system that includes it.", SEARLE),
    )),
)


def quiz_markup(key, label, questions):
    chunks = ['<form class="rt-quiz card" id="'+esc(key)+'"><h3>'+esc(label)+'</h3>']
    for i, (prompt, options, answer, explanation, source) in enumerate(questions, 1):
        chunks.append(
            '<fieldset data-answer="'+str(answer)+'" data-correct-label="'+esc(options[answer])+'">'
            '<legend>'+str(i)+'. '+esc(prompt)+'</legend>'
        )
        for n, choice in enumerate(options):
            chunks.append('<label class="rt-choice"><input type="radio" name="'+esc(key)+'-'+str(i)
                          +'" value="'+str(n)+'"><span>'+esc(choice)+'</span></label>')
        chunks.append(
            '<p class="rt-feedback" data-rt-explanation hidden><strong data-rt-verdict></strong>'
            +esc(explanation)+' <a href="'+esc(source[1])+'">Source: '+esc(source[0])+'</a>.</p></fieldset>'
        )
    chunks.append(
        '<div class="rt-actions"><button type="submit">Check answers</button>'
        '<button type="reset">Reset quiz</button></div><p role="status" tabindex="-1" data-rt-quiz-status></p></form>'
    )
    return ''.join(chunks)


PATHS = (
    ("Spot weak arguments", (("Straw man","/ideas/straw-man/"), ("False dilemma","/ideas/false-dilemma/"),
                              ("Practise fallacies","#fallacies"))),
    ("Make better judgments", (("Heuristics","/ideas/heuristics/"), ("Anchoring","/ideas/anchoring/"),
                                ("Practise biases","#biases"))),
    ("Start with Stoicism", (("Stoicism","/ideas/stoicism/"), ("Meditations","/ideas/meditations/"),
                              ("What is within our power","/ideas/epictetus-power/"))),
)

def paths_markup():
    return '<section><h2>Guided reading</h2><div class="rt-paths">' + ''.join(
        '<article class="card"><h3>'+esc(title)+'</h3><ol>'
        + ''.join('<li><a href="'+esc(path)+'">'+esc(label)+'</a></li>' for label,path in links)
        + '</ol></article>' for title,links in PATHS
    ) + '</div></section>'

def learning_fragment():
    return (
        '<div class="reader-tools"><h1>Learn and practise</h1><p>Review saved poetry words, then test your reasoning with short, sourced quizzes.</p>'
        '<nav aria-label="Learning page"><a href="#vocab">Vocabulary</a> · '
        + ' · '.join('<a href="#'+esc(key)+'">'+esc(label)+'</a>' for key, label, _ in QUIZZES)
        + '</nav><section class="card rt-vocab" id="vocab"><h2>Personal vocabulary</h2><p data-rt-vocab-count></p>'
        '<div data-rt-review aria-label="Vocabulary flashcard"></div><details><summary>Show my saved words</summary>'
        '<ul data-rt-wordlist></ul></details><p class="muted">Nothing syncs. Remembered words return after 1, 3, 7, 14, then 30 days.</p></section>'
        + paths_markup()
        + '<section><h2>Practice quizzes</h2><p>These are practice questions, not personality or clinical assessments.</p>'
        + ''.join(quiz_markup(key,label,questions) for key,label,questions in QUIZZES)
        + '</section><noscript><p>Enable JavaScript to use the vocabulary reviews and quiz checks.</p></noscript></div>'
    )
