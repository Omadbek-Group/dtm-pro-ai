import React, { useEffect, useState } from 'react';
import { Pencil, PenLine, Target, ClipboardList } from 'lucide-react';
import { call } from '../api';
import { useLoad } from './Student';

export const LEVELS = [[1, 'Boshlang‘ich', 'Mavzularni boshidan o‘rganaman'], [2, 'O‘rta', 'Asosini bilaman, masalada qiynalaman'], [3, 'Kuchli', 'Murakkab masalalar kerak']];
// tilni nima uchun o‘rganadi (backend: level_topics.PURPOSES)
export const PURPOSES = [['dtm', 'DTM imtihoni', 'Imtihon mavzulari va testlar'], ['ish', 'Ish', 'Suhbat, topshiriq, mijoz bilan gaplashish'], ['muloqot', 'Kundalik muloqot', 'Tanishuv, bozor, do‘stlar'], ['sayohat', 'Sayohat', 'Aeroport, mehmonxona, yo‘l so‘rash'], ['oqish', 'Shu tilda o‘qish', 'Dars, ma’ruza, matn bilan ishlash']];
const LANGS = ['Ingliz tili', 'Nemis tili', 'Xitoy tili', 'Koreys tili', 'Arab tili', 'Turk tili'];
const english = (r) => r.name.includes('ingliz tili');   // bunday yo‘nalishga faqat ingliz tilidan topshiriladi (backend: otish.programs)
const num = (x) => String(x).replace('.', ',');
const cut = (r) => (r.contract ? `, o‘tgan yili ${num(r.contract)} ball` : '');

/* Universitet va yo‘nalish. value: { otm, name, form, lang, pair } | null (hali bilmaydi) | undefined (tanlanmagan) */
export function GoalPick({ value, onChange, subjects }) {
  const [otms, setOtms] = useState([]);
  const [otm, setOtm] = useState(value?.otm || (value === null ? '-' : ''));
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => { call('/programs').then((r) => setOtms(r.otms)).catch((e) => setErr(e.message)); }, []);
  useEffect(() => {
    setRows(null);
    if (!otm || otm === '-') return undefined;
    let live = true;
    call('/programs?otm=' + encodeURIComponent(otm)).then((r) => live && setRows(r.programs)).catch((e) => live && setErr(e.message));
    return () => { live = false; };
  }, [otm]);
  const same = (r) => value && ['name', 'form', 'lang'].every((k) => r[k] === value[k]) && r.pair === value.pair.split('|').map((s) => (LANGS.includes(s) ? 'Chet tili' : s)).join('|');
  const at = rows ? rows.findIndex(same) : -1;
  const open = (r) => r.pair.split('|').every((s) => s === 'Chet tili' || subjects.includes(s));
  const put = (r, lang) => onChange({ otm, name: r.name, form: r.form, lang: r.lang, pair: r.pair.replace('Chet tili', lang) });
  const lang = value?.pair.split('|').find((s) => LANGS.includes(s)) || LANGS[0];
  return (
    <fieldset className="picks goalpick">
      <legend>Qaysi universitetga kirmoqchisiz?</legend>
      <select value={otm} aria-label="Universitet" onChange={(e) => { setOtm(e.target.value); onChange(e.target.value === '-' ? null : undefined); }}>
        <option value="" disabled>Universitetni tanlang</option>
        <option value="-">Hali bilmayman</option>
        {otms.map((o) => <option key={o} value={o}>{o}</option>)}
      </select>
      {otm && otm !== '-' && (
        <select value={at < 0 ? '' : at} aria-label="Yo‘nalish" disabled={!rows} onChange={(e) => put(rows[e.target.value], english(rows[e.target.value]) ? LANGS[0] : lang)}>
          <option value="" disabled>{rows ? 'Yo‘nalishni tanlang' : 'Yuklanmoqda…'}</option>
          {(rows || []).map((r, i) => (
            <option key={i} value={i} disabled={!open(r)}>{r.name} ({r.form.toLowerCase()}, {r.lang.toLowerCase()}){open(r) ? cut(r) : ', bu fandan savol hali yo‘q'}</option>
          ))}
        </select>
      )}
      {at >= 0 && rows[at].pair.includes('Chet tili') && (
        <select value={lang} aria-label="Chet tili" onChange={(e) => put(rows[at], e.target.value)}>
          {(english(rows[at]) ? LANGS.slice(0, 1) : LANGS).map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
      )}
      {value && <p className="muted">Imtihon fanlari: {value.pair.split('|').join(' va ')}. Majburiy fanlar: ona tili, matematika, O‘zbekiston tarixi.</p>}
      {err && <p className="error">{err}</p>}
    </fieldset>
  );
}

/* Bosh sahifada: maqsadgacha necha ball qolgani va shu yo‘nalish fanlari */
export function GoalCard({ user, nav, onChoose }) {
  const [d] = useLoad(() => call('/me/goal'), [JSON.stringify(user.goal)]);
  if (!user.goal) {
    return (
      <section className="goal none">
        <div><h3>Qaysi universitetga kirmoqchisiz?</h3><p>Yo‘nalishni tanlang: o‘tish ballini va unga necha ball yetmayotganini ko‘rsatamiz.</p></div>
        <button className="primary" onClick={onChoose}><Target size={18} /> Universitet tanlash</button>
      </section>
    );
  }
  if (!d?.goal) return null;
  const need = [['Kontrakt', d.contract], ['Grant', d.grant]].filter(([, b]) => b);
  const next = need.find(([, b]) => d.total < b);
  const tested = d.parts.some((p) => p.test !== null || p.cert !== null);
  const at = (b) => `${(b / d.max) * 100}%`;
  return (
    <section className="goal">
      <div className="goalhead">
        <div><h3>{d.goal.name}</h3><p>{d.goal.otm}, {d.goal.form.toLowerCase()} ta’lim, {d.goal.lang.toLowerCase()} tilida</p></div>
        <button className="iconbtn" onClick={onChoose} aria-label="Maqsadni o‘zgartirish"><Pencil size={17} /></button>
      </div>
      <p className="goalsay">
        {tested && <><b>{num(d.total)}</b> ball </>}
        <span>{!tested ? 'Hali DTM testi topshirmagansiz. Birinchi natijadan keyin shu yerda ko‘rasiz.'
          : !need.length ? 'Bu yo‘nalish uchun o‘tgan yilgi o‘tish balli e’lon qilinmagan.'
          : next ? `${next[0]} uchun yana ${num(Math.round((next[1] - d.total) * 10) / 10)} ball kerak`
          : 'O‘tgan yilgi o‘tish ballidan yuqorisiz'}</span>
      </p>
      <div className="road" role="img" aria-label={`${d.max} balldan ${d.total}. ${need.map(([n, b]) => `${n}: ${b}`).join(', ')}`}>
        <i style={{ width: at(d.total) }} />
        {need.map(([n, b]) => <em key={n} className={(b / d.max > 0.5 ? 'end ' : '') + (n === 'Grant' ? 'up' : '')} style={{ left: at(b) }}><small>{n} {num(b)}</small></em>)}
      </div>
      <details className="goalmore"><summary>Fanlar bo‘yicha ball</summary>
      <ul className="goalparts">
        {d.parts.map((p) => {
          const got = p.cert !== null ? p.cert : p.test;
          return <li key={p.name + p.max}><span>{p.name}{p.max === 11 && ' (majburiy)'}</span><i><em style={{ width: `${((got || 0) / p.max) * 100}%` }} /></i><b>{got === null ? 'topshirilmagan' : `${num(got)} / ${num(p.max)}`}</b></li>;
        })}
      </ul>
      <p className="muted small">Har fandan oxirgi DTM natijangiz olinadi. O‘tish ballari {d.year} qabulidan, yangi yilda o‘zgarishi mumkin.</p>
      </details>
      <div className="goalbtns">
        <button className="primary" onClick={() => nav('exams')}><ClipboardList size={17} /> Testlar</button>
        <button className="ghost" onClick={() => nav('mashq')}><PenLine size={17} /> Yozma mashq</button>
      </div>
    </section>
  );
}
