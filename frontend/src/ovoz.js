/* Brauzerning o‘z ovozi va nutqni tanishi: bepul va cheklovsiz. Gapir ovozi (server) kuniga bir necha marta yaratiladi, xolos. */
export const SPEECH_LANG = { en: 'en-GB', de: 'de-DE', zh: 'zh-CN', ru: 'ru-RU', ko: 'ko-KR', ar: 'ar-SA', tr: 'tr-TR' };

/* Shu tildagi ovozlar, eng tabiiysi oldin. Boshqa til ovozi hech qachon tanlanmaydi: u so‘zni buzib o‘qiydi. */
export function rank(voices, lang) {
  const code = (v) => v.lang.toLowerCase().replace('_', '-');
  const score = (v) => (/natural|neural|online|premium|enhanced|siri/i.test(v.name) ? 4 : 0) + (/google/i.test(v.name) ? 3 : 0)
    - (/compact|espeak|eloquence/i.test(v.name) ? 5 : 0) + (code(v) === SPEECH_LANG[lang].toLowerCase() ? 1 : 0);
  return voices.filter((v) => code(v).split('-')[0] === lang).sort((a, b) => score(b) - score(a));
}
export const voicesFor = (lang) => rank(window.speechSynthesis?.getVoices() || [], lang);

/* Chrome ovozlar ro‘yxatini kechroq beradi */
const loaded = () => new Promise((done) => {
  const synth = window.speechSynthesis;
  if (synth.getVoices().length) { done(); return; }
  synth.addEventListener('voiceschanged', done, { once: true });
  setTimeout(done, 1000);
});

/* Matnni o‘qiydi. false — bu qurilmada shu til ovozi yo‘q yoki o‘qib bo‘lmadi */
export async function speak(text, lang, rate = 0.92) {
  const synth = window.speechSynthesis;
  if (!synth) return false;
  await loaded();
  const [voice] = voicesFor(lang);
  if (!voice && synth.getVoices().length) return false;
  synth.cancel();
  return new Promise((done) => {
    const u = new SpeechSynthesisUtterance(text);
    if (voice) u.voice = voice;
    u.lang = voice?.lang || SPEECH_LANG[lang];
    u.rate = rate;
    u.onend = () => done(true);
    u.onerror = (e) => done(e.error === 'canceled' || e.error === 'interrupted');
    synth.speak(u);
  });
}

/* Xitoy va koreys matni belgilab, boshqalari so‘zlab solishtiriladi */
export const parts = (text, lang) => (lang === 'zh' || lang === 'ko' ? [...text] : text.split(/\s+/).filter(Boolean));
const clean = (s, lang) => s.normalize('NFKC').toLocaleLowerCase(lang)      // turkchada I → ı
  .replace(/ё/g, 'е').replace(/[أإآ]/g, 'ا').replace(/[^\p{L}\p{N}]/gu, '');

/* Qaysi so‘zlar eshitildi: eng uzun umumiy ketma-ketlik. Tinish belgisi va bo‘sh joy xato hisoblanmaydi */
function heardMarks(target, heard, lang) {
  const a = target.map((w) => clean(w, lang)); const b = heard.map((w) => clean(w, lang)).filter(Boolean);
  const n = Array.from({ length: a.length + 1 }, () => new Array(b.length + 1).fill(0));
  for (let i = a.length - 1; i >= 0; i -= 1) for (let j = b.length - 1; j >= 0; j -= 1) n[i][j] = a[i] === b[j] ? n[i + 1][j + 1] + 1 : Math.max(n[i + 1][j], n[i][j + 1]);
  const marks = a.map((w) => !w);
  for (let i = 0, j = 0; i < a.length && j < b.length;) {
    if (a[i] === b[j]) { marks[i] = true; i += 1; j += 1; } else if (n[i + 1][j] >= n[i][j + 1]) i += 1; else j += 1;
  }
  return marks;
}

/* Tanish xizmati bir nechta taxmin beradi: eng yaqini olinadi */
export function compare(text, guesses, lang) {
  const target = parts(text, lang);
  const good = (m) => m.filter(Boolean).length;
  return guesses.map((heard) => ({ heard, marks: heardMarks(target, parts(heard, lang), lang) }))
    .reduce((x, y) => (good(y.marks) > good(x.marks) ? y : x));
}

/* Mikrofondan bitta gap. Promise: taxminlar ro‘yxati; xatoda Error(code). stop() — gapirib bo‘ldim */
export const canListen = () => !!(window.SpeechRecognition || window.webkitSpeechRecognition);
export function listen(lang) {
  const r = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
  r.lang = SPEECH_LANG[lang];
  r.maxAlternatives = 5;
  let late;
  const heard = new Promise((ok, no) => {
    r.onresult = (e) => ok([...e.results[0]].map((x) => x.transcript));
    r.onerror = (e) => no(new Error(e.error));
    r.onend = () => { clearTimeout(late); no(new Error('no-speech')); };
    late = setTimeout(() => r.stop(), 12000);
    r.start();
  });
  return { heard, stop: () => r.stop(), cancel: () => { r.onresult = null; r.abort(); } };
}
