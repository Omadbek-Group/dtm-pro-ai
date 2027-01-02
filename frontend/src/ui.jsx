import React, { useEffect, useRef, useState } from 'react';
import { BookOpen, Headphones, Mic, PenLine } from 'lucide-react';
import { API } from './api';
import Belgi from './Belgi';
import BubbleField from './BubbleField';
import { switchNight, useNight } from './tema';
import { newLetters, switchLetters } from './alifbo';
import { calm, slideDown } from './motion';

const PULL = 70;      // shuncha piksel tortilsa oyna yopiladi

/* Telefondagi oyna tepasidagi chiziqcha: bosilsa yoki pastga tortilsa oyna tushib yopiladi */
export function Grip({ onClose }) {
  const y = useRef(null);      // barmoq qo‘yilgan joy
  const pulled = useRef(0);
  const sheet = (e) => e.currentTarget.parentElement;
  const start = (e) => { y.current = e.clientY; pulled.current = 0; e.currentTarget.setPointerCapture(e.pointerId); };
  const move = (e) => {
    if (y.current === null) return;
    pulled.current = Math.max(0, e.clientY - y.current);
    Object.assign(sheet(e).style, { animation: 'none', transition: '', translate: `0 ${pulled.current}px` });
  };
  const end = (e) => {
    if (y.current === null) return;
    y.current = null;
    if (e.type === 'pointerup' && pulled.current > PULL) slideDown(sheet(e), onClose, pulled.current);
    else Object.assign(sheet(e).style, { transition: 'translate .2s', translate: '0 0' });
  };
  return (
    <button type="button" className="grip" aria-label="Yopish" onPointerDown={start} onPointerMove={move} onPointerUp={end} onPointerCancel={end}
      onClick={(e) => pulled.current < 6 && slideDown(sheet(e), onClose)} />
  );
}

const MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'];

export function fmtDate(s, withTime = true) {
  if (!s) return '—';
  const d = new Date(s);
  if (Number.isNaN(d.getTime())) return s;
  const date = `${d.getDate()}\u2060-\u2060${MONTHS[d.getMonth()]},\u00a0${d.getFullYear()}`; // \u2060, \u00a0: sana qator oxirida bo‘linib ketmasin
  if (!withTime) return date;
  return `${date}\u00a0· ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

export const fmtMoney = (n) => (n ? `${Number(n).toLocaleString('ru-RU').replace(/,/g, ' ')} so‘m` : 'Bepul');

export const KIND = {
  dtm: { label: 'DTM mock', color: 'indigo' },
  cefr: { label: 'Multilevel', color: 'teal' },
  subject: { label: 'Fan sertifikati', color: 'orange' },
  ielts: { label: 'IELTS', color: 'indigo' },
  daraja: { label: 'Til sertifikati', color: 'teal' },
  sat: { label: 'SAT', color: 'indigo' },
  quiz: { label: 'Telegram quiz', color: 'teal' },
  olimp: { label: 'Olimpiada', color: 'amber' },
  maktab: { label: 'Maktabga tayyorlov', color: 'teal' },
  dastur: { label: 'Dasturlash tili', color: 'indigo' },
  prava: { label: 'Prava', color: 'orange' },
};

export const STATE = {
  upcoming: ['Tez kunda', 'gray'],
  open: ['Topshirish ochiq', 'green'],
  waiting_results: ['Natija kutilmoqda', 'amber'],
  results: ['Natijalar e’lon qilindi', 'indigo'],
};

export function Badge({ color = 'gray', children }) {
  return <span className={'badge ' + color}>{children}</span>;
}

export function Empty({ children }) {
  return <div className="empty"><span className="abcd" aria-hidden="true"><i>A</i><i>B</i><i>C</i><i>D</i></span>{children}</div>;
}

/* Yuklanayotgan joy: kulrang bloklar (harakat.css) */
export const Yuk = () => <div className="yuk" role="status" aria-label="Yuklanmoqda"><i /><i /><i /></div>;

/* 0 dan songacha sanaydi. Ekran o‘quvchi dasturga tayyor sonning o‘zi aytiladi */
export function Sanoq({ son, ms = 1700, kut = 350, yoz }) {
  const [n, setN] = useState(calm() ? son : 0);
  useEffect(() => {
    if (calm()) { setN(son); return undefined; }
    let raf; const bosh = performance.now() + kut;
    const qadam = (t) => {
      const p = Math.max(0, Math.min(1, (t - bosh) / ms));
      setN(son * (p < 0.5 ? 4 * p ** 3 : 1 - ((-2 * p + 2) ** 3) / 2));
      if (p < 1) raf = requestAnimationFrame(qadam);
    };
    raf = requestAnimationFrame(qadam);
    return () => cancelAnimationFrame(raf);
  }, [son, ms, kut]);
  return <><span aria-hidden="true">{yoz(n)}</span><span className="sr">{yoz(son)}</span></>;
}

/* Sahifa boshidagi varaq: asosiy raqam doirachalar bilan yoziladi */
export function Sheet({ text, label, value }) {
  return <section className="shero"><BubbleField text={text} /><p><span>{label}</span>{value && <b>{value}</b>}</p></section>;
}

export function Stat({ label, value, hint, icon: Icon, tone = 'indigo' }) {
  return (
    <div className="stat">
      {Icon && (
        <div className={'staticon ' + tone}>
          <Icon size={19} />
        </div>
      )}
      <div>
        <small>{label}</small>
        <b>{value ?? '—'}</b>
        {hint && <span>{hint}</span>}
      </div>
    </div>
  );
}

/* Bo‘lim rangi (app.css, .sk-*): Listening, Reading, Writing, Speaking va boshqalar */
export const sk = (section) => (section ? ' sk-' + section : '');

/* Til imtihoni bo‘limining sarlavhasi: har bo‘lim o‘z rangi va belgisida */
const BOLIM = { listening: [Headphones, 'Listening', 'Avval savolni o‘qing, keyin yozuvni tinglang'], reading: [BookOpen, 'Reading', 'Javob matnning ichida, uni topib belgilang'],
  writing: [PenLine, 'Writing', 'Reja tuzing, yozing, oxirida o‘qib chiqing'], speaking: [Mic, 'Speaking', 'Baland va aniq gapiring, to‘xtab qolmang'] };
export function SecBand({ section, name, about, children }) {
  if (!BOLIM[section]) return null;
  const [Ic, title, tip] = BOLIM[section];
  return <div className={'secband sk-' + section}><i><Ic size={24} /></i><div><b>{name || title}</b><small>{about || tip}</small></div>{children}</div>;
}

export function Bar({ value, max = 100, tone }) {
  const p = max ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
  const t = tone || (p >= 70 ? 'good' : p >= 45 ? 'mid' : 'low');
  return (
    <div className="bar">
      <i className={t} style={{ width: p + '%' }} />
    </div>
  );
}

/* Jadval. Telefonda har qator ro‘yxat bandiga aylanadi (phone.css), ustun nomi katakning o‘zida ko‘rinadi */
export function Table({ className = '', children }) {
  const ref = useRef(null);
  useEffect(() => {
    const heads = [...ref.current.querySelectorAll('thead th')].map((h) => h.textContent);
    for (const row of ref.current.tBodies[0]?.rows || []) {
      [...row.cells].forEach((c, i) => { c.dataset.label = (c.colSpan === 1 && heads[i]) || ''; });
    }
  });
  const stack = React.Children.toArray(children).some((c) => c.type === 'thead'); // sarlavhasiz kichik jadval telefonda ham sig‘adi
  return <table ref={ref} className={`table ${stack ? 'stack ' : ''}${className}`}>{children}</table>;
}

/* Xitoy va koreys tilida daraja o‘z imtihoni nomi bilan: HSK 3 = B1, HSK 4 = B2 … (vazirlikning 3515-son ro‘yxati, lex.uz/docs/6943986) */
const LEVEL_EXAM = { 'Xitoy tili': 'HSK', 'Koreys tili': 'TOPIK' };
export const langLevel = (subject, level) => (LEVEL_EXAM[subject] && level ? `${LEVEL_EXAM[subject]} ${['A1', 'A2', 'B1', 'B2', 'C1', 'C2'].indexOf(level) + 1}` : level);

export function levelTone(kind, level) {
  if (!level) return 'gray';
  if (kind === 'ielts') { const b = Number(level); return b >= 7 ? 'green' : b >= 6 ? 'teal' : b >= 5 ? 'amber' : 'red'; }
  if (kind === 'cefr') return { C1: 'green', B2: 'teal', B1: 'indigo', 'B1 dan past': 'amber', A2: 'amber', A1: 'red' }[level] || 'gray';
  if (kind === 'daraja' || level.startsWith('O‘t')) return level === 'O‘tdi' || level.endsWith('bosqich') ? 'green' : 'amber';
  if (kind === 'subject') return level.startsWith('A') ? 'green' : level.startsWith('B') ? 'teal' : level.startsWith('C') ? 'amber' : 'red';
  return { Oltin: 'amber', Kumush: 'indigo', Bronza: 'orange', 'A’lo': 'green', Yaxshi: 'teal', 'O‘rta': 'amber', Past: 'red' }[level] || 'gray';
}

/* Savol matni: [[img:fayl]] — rasm, [[belgi:nom]] — yo‘l belgisi, ^{…} — yuqori indeks, _{…} — quyi indeks, yangi qator. */
const TOKEN = /(\[\[img:[A-Za-z0-9_.-]+\]\]|\[\[belgi:[a-z0-9-]+\]\]|\^\{[^{}]*\}|_\{[^{}]*\}|\n)/;
/* translate="no": matn o‘zi o‘girilmaydi, savolni chaqiruvchi alifbo.js dagi speller() bilan o‘giradi */
export function RichText({ text, as: Tag = 'span', className, translate = 'no' }) {
  const parts = String(text ?? '').split(TOKEN).filter((x) => x !== '');
  return (
    <Tag className={'rich ' + (className || '')} translate={translate} dir="auto">
      {parts.map((p, i) => {
        if (p.startsWith('[[img:')) return <img key={i} className="qimg" alt="rasm" loading="lazy" src={`${API}/media/${p.slice(6, -2)}`} />;
        if (p.startsWith('[[belgi:')) return <Belgi key={i} nom={p.slice(8, -2)} />;
        if (p.startsWith('^{')) return <sup key={i}>{p.slice(2, -1)}</sup>;
        if (p.startsWith('_{')) return <sub key={i}>{p.slice(2, -1)}</sub>;
        if (p === '\n') return <br key={i} />;
        return <React.Fragment key={i}>{p}</React.Fragment>;
      })}
    </Tag>
  );
}

/* Multilevel natijasi 75 ballik shkalada (ichki foiz × 0,75) */
export const ml75 = (percent) => String(Math.round((percent || 0) * 0.75 * 10) / 10).replace('.', ',');

/* Interfeysi ham chet tilida bo‘lgan imtihonlar */
export const FOREIGN_EXAMS = ['ielts', 'cefr', 'daraja', 'sat'];

export const PARTS = [['full', 'To‘liq test'], ['listening', 'Listening'], ['reading', 'Reading'], ['writing', 'Writing']];
export const PART_LABEL = Object.fromEntries(PARTS);

/* IELTS / Multilevel: to‘liq test yoki bitta bo‘limni tanlash */
export function PartPick({ value, onChange, prices, disabled = [], skills }) {
  return (
    <div className="partpick">
      {PARTS.map(([v, l], i) => (
        <button type="button" key={v} className={value === v ? 'on' : ''} disabled={disabled.includes(v)} onClick={() => onChange(v)}>
          {(i && skills?.[i - 1]) || l}{prices?.[v] != null && <small>{fmtMoney(prices[v])}</small>}
        </button>
      ))}
    </div>
  );
}

/* Logo: javoblar varaqasidagi bo‘yalgan doiracha */
/* Mualliflar qatori va alifbo tanlovi: bosh sahifada ham, ichkarida ham */
export function Credit({ names = true }) {
  const night = useNight();
  return (
    <div className="credit">
      {names && <span><b>Saminov school</b><b>Omadbek Group</b><span>G‘oya muallifi: Abduvohid Maxmudjonov</span></span>}
      <span className="creditbtns">
      <button onClick={switchNight}>{night ? 'Kunduzgi rejim' : 'Tungi rejim'}</button>
      <button translate="no" onClick={switchLetters}>{newLetters ? 'Eski alifbo (o‘, g‘, sh, ch)' : 'Yangi alifbo (ö, ğ, ş, ç)'}</button>
      </span>
    </div>
  );
}

export function Logo({ sub }) {
  return (
    <div className="logo2">
      <svg className="logomark" viewBox="0 0 36 36" aria-hidden="true">
        <circle cx="18" cy="18" r="15" fill="none" stroke="currentColor" strokeWidth="2.5" />
        <circle cx="18" cy="18" r="9" fill="currentColor" />
      </svg>
      <div><b>DTM PRO <span>AI</span></b>{sub && <small>{sub}</small>}</div>
    </div>
  );
}
