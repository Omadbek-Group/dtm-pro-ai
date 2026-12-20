import React from 'react';
import { API } from './api';

const MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'];

export function fmtDate(s, withTime = true) {
  if (!s) return '—';
  const d = new Date(s);
  if (Number.isNaN(d.getTime())) return s;
  const date = `${d.getDate()}-${MONTHS[d.getMonth()]}, ${d.getFullYear()}`;
  if (!withTime) return date;
  return `${date} · ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

export const fmtMoney = (n) => (n ? `${Number(n).toLocaleString('ru-RU').replace(/,/g, ' ')} so‘m` : 'Bepul');

export const KIND = {
  dtm: { label: 'DTM mock', color: 'indigo' },
  cefr: { label: 'Multilevel', color: 'teal' },
  subject: { label: 'Fan mock', color: 'orange' },
  ielts: { label: 'IELTS', color: 'indigo' },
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
  return <div className="empty">{children}</div>;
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

export function Bar({ value, max = 100, tone }) {
  const p = max ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
  const t = tone || (p >= 70 ? 'good' : p >= 45 ? 'mid' : 'low');
  return (
    <div className="bar">
      <i className={t} style={{ width: p + '%' }} />
    </div>
  );
}

export function levelTone(kind, level) {
  if (!level) return 'gray';
  if (kind === 'ielts') { const b = Number(level); return b >= 7 ? 'green' : b >= 6 ? 'teal' : b >= 5 ? 'amber' : 'red'; }
  if (kind === 'cefr') return { C1: 'green', B2: 'teal', B1: 'indigo', 'B1 dan past': 'amber', A2: 'amber', A1: 'red' }[level] || 'gray';
  if (kind === 'subject') return level.startsWith('A') ? 'green' : level.startsWith('B') ? 'teal' : level.startsWith('C') ? 'amber' : 'red';
  return { 'A’lo': 'green', Yaxshi: 'teal', 'O‘rta': 'amber', Past: 'red' }[level] || 'gray';
}

/* Savol matni: [[img:fayl]] — rasm, ^{…} — yuqori indeks, _{…} — quyi indeks, yangi qator. */
const TOKEN = /(\[\[img:[A-Za-z0-9_.-]+\]\]|\^\{[^{}]*\}|_\{[^{}]*\}|\n)/;
export function RichText({ text, as: Tag = 'span', className }) {
  const parts = String(text ?? '').split(TOKEN).filter((x) => x !== '');
  return (
    <Tag className={className}>
      {parts.map((p, i) => {
        if (p.startsWith('[[img:')) return <img key={i} className="qimg" alt="rasm" loading="lazy" src={`${API}/media/${p.slice(6, -2)}`} />;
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

export const PARTS = [['full', 'To‘liq test'], ['listening', 'Listening'], ['reading', 'Reading'], ['writing', 'Writing']];
export const PART_LABEL = Object.fromEntries(PARTS);

/* IELTS / Multilevel: to‘liq test yoki bitta bo‘limni tanlash */
export function PartPick({ value, onChange, prices, disabled = [] }) {
  return (
    <div className="partpick">
      {PARTS.map(([v, l]) => (
        <button type="button" key={v} className={value === v ? 'on' : ''} disabled={disabled.includes(v)} onClick={() => onChange(v)}>
          {l}{prices?.[v] != null && <small>{fmtMoney(prices[v])}</small>}
        </button>
      ))}
    </div>
  );
}

/* Logo: javoblar varaqasidagi bo‘yalgan doiracha */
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

/* Javoblar varaqasi (OMR). Bosh sahifadagi asosiy rasm: doirachalar bir marta, ketma-ket bo‘yaladi. */
const KEY = 'DBACDBADCBACDDBCABDACBBDACADCB';
const pick = (n) => 'ABCD'.indexOf(KEY[(n - 1) % KEY.length]);
export function AnswerSheet({ rows = 10, cols = 3, filled = 27, mini = false, animate = true }) {
  const total = rows * cols;
  return (
    <div className={'omr' + (mini ? ' mini' : '') + (animate ? ' anim' : '')} aria-hidden="true">
      {!mini && (
        <div className="omrhead">
          <div><b>Javoblar varaqasi</b><small>DTM mock, Kimyo va Biologiya</small></div>
          <span className="omrtime">02:47:12</span>
        </div>
      )}
      <div className="omrcols" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}>
        {Array.from({ length: cols }).map((_, c) => (
          <div className="omrcol" key={c}>
            {Array.from({ length: rows }).map((__, r) => {
              const n = c * rows + r + 1;
              const done = n <= filled;
              return (
                <div className={'omrrow' + (n === filled + 1 ? ' cur' : '')} key={n}>
                  <span className="omrno">{n}</span>
                  {['A', 'B', 'C', 'D'].map((l, k) => (
                    <i key={l} className={done && pick(n) === k ? 'on' : ''} style={done && pick(n) === k ? { '--d': n } : undefined}>{l}</i>
                  ))}
                </div>
              );
            })}
          </div>
        ))}
      </div>
      {!mini && (
        <div className="omrfoot">
          <span>Belgilangan: {filled} / {total}</span>
          <b>156,4 ball</b>
        </div>
      )}
    </div>
  );
}
