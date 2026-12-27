import React, { useState } from 'react';
import { ArrowLeft, Atom, Code, Dna, FlaskConical, Lightbulb, Play, Puzzle, Sigma } from 'lucide-react';
import { call } from '../api';
import { Badge, Empty, levelTone, Table } from '../ui';
import { num } from './English';
import { SkillTile } from './Daraja';
import { useLoad } from './Student';

/* fan: [ikonka, rang, nimalar so‘raladi] */
const LOOK = {
  Matematika: [Sigma, 'reading', 'Sonlar, algebra, geometriya'], Fizika: [Atom, 'essay', 'Mexanika, elektr, optika'],
  Kimyo: [FlaskConical, 'listening', 'Hisoblash, organik kimyo'], Biologiya: [Dna, 'test', 'Genetika, hujayra, DNK'],
  'IT va dasturlash': [Code, 'writing', 'Algoritm, Python, tarmoq'], Mantiq: [Puzzle, 'moslash', 'Mulohaza, tarozi, reja'],
  'Tanqidiy fikrlash': [Lightbulb, 'reading', 'Dalil, taxmin, fikrdagi xato'],
};
const MANBA = 'https://gov.uz/oz/edu/news/view/234608';

function Ranking({ subject }) {
  const [d] = useLoad(() => call('/olimp/ranking?subject=' + encodeURIComponent(subject)), [subject]);
  if (!d) return <p className="muted">Yuklanmoqda…</p>;
  if (!d.rows.length) return <Empty>Bu oy hali hech kim qatnashmadi. Birinchi bo‘ling!</Empty>;
  return (
    <div className="tablewrap">
      <Table className="compact">
        <thead><tr><th>O‘rin</th><th>O‘quvchi</th><th>Ball</th><th>Vaqt</th><th>Medal</th></tr></thead>
        <tbody>
          {d.rows.map((r) => (
            <tr key={r.rank} className={r.me ? 'me' : ''}>
              <td><b>{r.rank}</b></td><td>{r.name}{r.me && ' (siz)'}</td><td><b>{num(r.score)}</b> / 100</td><td>{num(r.minutes)} daqiqa</td>
              <td><Badge color={levelTone('olimp', r.level)}>{r.level}</Badge></td>
            </tr>
          ))}
        </tbody>
      </Table>
    </div>
  );
}

/* Olimpiada zali: fan tanlanadi, qoidalar va oylik reyting shu yerda */
export function Olimp({ f, mine, go, busy, onBack }) {
  const first = f.subjects.find((s) => mine.includes(s)) || f.subjects[0];
  const [subject, setSubject] = useState(first);      // reyting fani
  const stages = f.stages.map((s, i) => `${['Oson', 'O‘rta', 'Qiyin'][i]}: ${s.count} ta savol, ${s.ball} balldan`);
  const rules = [`${f.questions} savol, ${f.duration} daqiqa, eng ko‘pi ${f.max_score} ball. Savollar osondan qiyinga qarab boradi.`, stages.join('. ') + '.',
    'Kalkulyator va telefonsiz yeching: haqiqiy olimpiadada ham ular taqiqlangan.', 'Oylik reytingga shu oydagi birinchi urinishingiz kiradi, keyingilari mashq uchun.'];
  const start = (s) => go({ kind: 'olimp', subject: s, rules }, s);
  return (
    <>
      <button className="ghost" onClick={onBack}><ArrowLeft size={16} /> Orqaga</button>
      <div className="certhub">
        <section className="certhero">
          <small>Bilimdonlar bellashuvi</small>
          <h2>Olimpiada</h2>
          <div className="certline" aria-hidden="true">{f.stages.map((s, i) => <i key={s.ball} className={'sk-' + ['test', 'listening', 'writing'][i]} style={{ flexGrow: s.ball * s.count }} />)}</div>
          <p>{stages.map((s) => <React.Fragment key={s}>{s}<br /></React.Fragment>)}</p>
          <p>Medallar: 50 balldan bronza, 70 balldan kumush, 85 balldan oltin.</p>
          <button className="certstart" disabled={!!busy} onClick={() => start(first)}><Play size={18} /> {busy === first ? 'Tayyorlanmoqda…' : `${first}: boshlash`}</button>
        </section>
        <div className="skills">
          {f.subjects.map((s) => { const [Ic, tone, about] = LOOK[s]; return (
            <SkillTile key={s} tone={tone} icon={Ic} kicker="Olimpiada" title={s} facts={[about]} busy={busy === s} disabled={!!busy} onClick={() => start(s)} />
          ); })}
        </div>
      </div>
      <h3 className="secthead">Shu oy reytingi</h3>
      <div className="seg wrap" role="group" aria-label="Reyting fani">{f.subjects.map((s) => <button key={s} className={s === subject ? 'on' : ''} aria-pressed={s === subject} onClick={() => setSubject(s)}>{s}</button>)}</div>
      <Ranking subject={subject} />
      <div className="panel">
        <h3>Haqiqiy olimpiada qanday o‘tadi?</h3>
        <p>Maktab o‘quvchilarining Asosiy olimpiadasi to‘rt bosqichda o‘tadi: maktab, tuman (shahar), hududiy va respublika. Tuman bosqichi test shaklida bo‘ladi: matematika, fizika, kimyo, biologiya va informatikaga 1 soat 30 daqiqa beriladi. Har fandan 3 nafar g‘olib hududiy bosqichga o‘tadi.</p>
        <p className="muted small">Manba: <a href={MANBA} target="_blank" rel="noreferrer">Maktabgacha va maktab ta’limi vazirligi</a>. Bu yerdagi savollarni o‘zimiz tuzganmiz, ular rasmiy olimpiada varianti emas, medal ham mashq uchun.</p>
      </div>
    </>
  );
}
