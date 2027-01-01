/* Yangi o‘zbek alifbosi (O‘RQ-1184): o‘ → ö, g‘ → ğ, sh → ş, ch → ç. Faqat ko‘rinish: baza, serverga ketadigan matn va fayllar o‘zgarmaydi.
   translate="no" ichidagi matn (chet tili, loginlar; savollarni speller() o‘giradi) qanday yozilgan bo‘lsa, shunday qoladi. */
const KEY = 'dtm_alifbo';
export const newLetters = localStorage.getItem(KEY) !== 'eski';
export const switchLetters = () => { localStorage.setItem(KEY, newLetters ? 'eski' : 'yangi'); window.location.reload(); };

const MAP = { o: 'ö', g: 'ğ', s: 'ş', c: 'ç', O: 'Ö', G: 'Ğ', S: 'Ş', C: 'Ç' };
// Qoidalar botdagi backend/alifbo.py bilan bir xil bo‘lishi shart (tests/test_alifbo.py solishtiradi).
// o‘zbekcha bo‘lmagan so‘zlar: English, Rasch, Deutsch, school, Click; login, pochta va havola; formulalar: CH₄, g'(x)
const FOREIGN = /^\/[a-z]|w|sch|ck|\[\[|^[^\p{L}]*(english|rasch|chrome|speech|chat|match|french)|\becho\b|\beach\b|scratch|[@_\\]|:\/\/|\p{L}\.\p{L}|[a-z][\d₀-₉]|ch[=≡]|≡ch|(^|[^\p{L}\d_])[og][‘’ʻʼ'`]([^\p{L}\d_]|$)/iu;
export const toNew = (text) => text.replace(/\S+/g, (word) => (FOREIGN.test(word) ? word
  : word.replace(/([og])[‘’ʻʼ'`]|([sc])h/gi, (_, a, b) => MAP[a || b])));

// harfning o‘zi haqidagi savollar: yangi yozuvda javobi o‘zgarib qoladi
const LETTERS = /harf|tovush|imlo|orfo|alifbo|bo.g.in|talaffuz|yozil|undosh|unli|jarangli|jarangsiz|tutuq|fonet/i;
const ENGLISH = /\b(the|which|what)\b/i;
/* Savol matnini o‘giruvchi: chet tili, inglizcha matn va harflar haqidagi ona tili savollari o‘z holicha qoladi */
export function speller(subject, q) {
  const text = [q.prompt, ...(q.options || [])].join(' ');
  const keep = !newLetters || !subject || ENGLISH.test(text) || (subject.endsWith(' tili') && (subject !== 'Ona tili' || LETTERS.test(text)));
  return keep ? (t) => t : toNew;
}

const SKIP = '[translate=no], [contenteditable], textarea, script, style, code, option:not([value])';
const ATTRS = ['placeholder', 'title', 'aria-label', 'label'];

function convertText(node) {
  const next = toNew(node.data);
  if (next !== node.data && !node.parentElement?.closest(SKIP)) node.data = next;
}
function convert(node) {
  if (node.nodeType === Node.TEXT_NODE) { convertText(node); return; }
  if (node.nodeType !== Node.ELEMENT_NODE) return;
  for (const el of [node, ...node.querySelectorAll(ATTRS.map((a) => `[${a}]`).join())]) {
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v && toNew(v) !== v && !el.closest('[translate=no]')) el.setAttribute(a, toNew(v));
    }
  }
  const walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) convertText(walk.currentNode);
}

/* React matnni o‘zi yangilaydi, shuning uchun har o‘zgarish chizilishidan oldin o‘giriladi */
export function startLetters(root) {
  if (!newLetters) return;
  new MutationObserver((list) => {
    for (const m of list) {
      if (m.type === 'childList') m.addedNodes.forEach(convert);
      else if (m.type === 'characterData') convertText(m.target);
      else {
        const v = m.target.getAttribute(m.attributeName);
        if (v && toNew(v) !== v && !m.target.closest('[translate=no]')) m.target.setAttribute(m.attributeName, toNew(v));
      }
    }
  }).observe(root, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  const ask = window.confirm.bind(window);
  window.confirm = (text) => ask(toNew(text));
}
