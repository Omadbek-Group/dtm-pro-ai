import React, { useState } from 'react';
import { ArrowLeft, CarFront, CircleParking, Gauge, GitFork, Lightbulb, Play, ShieldCheck, TrafficCone, TrainFront, Users, Waypoints, OctagonAlert } from 'lucide-react';
import Belgi from '../Belgi';
import { SkillTile } from './Daraja';

const LOOK = [[OctagonAlert, 'writing'], [Gauge, 'listening'], [CircleParking, 'reading'], [GitFork, 'test'], [TrafficCone, 'listening'], [Waypoints, 'essay'], [Users, 'reading'], [TrainFront, 'writing'], [ShieldCheck, 'test'], [Lightbulb, 'essay']];

/* Prava: haydovchilik guvohnomasi nazariy testiga tayyorlov. DTM fanlaridan alohida bo‘lim */
export function Prava({ f, go, busy, onBack }) {
  const [sign, setSign] = useState('');
  const exam = () => go({ kind: 'prava', subject: 'imtihon', rules: [
    `${f.questions} savol, ${f.duration} daqiqa. Kamida ${f.pass} tasi to‘g‘ri bo‘lsa, «O‘tdi» chiqadi.`,
    'Oxirida har savolga izoh va qoidaning bandi ko‘rsatiladi.'] }, 'imtihon');
  const topic = (t) => go({ kind: 'prava', subject: t, rules: [`${f.topic_questions} savol, ${f.topic_questions} daqiqa. Har to‘g‘ri javob 1 ball.`, 'Oxirida har savolga izoh ko‘rsatiladi.'] }, t);
  return (
    <>
      <button className="ghost" onClick={onBack}><ArrowLeft size={16} /> Orqaga</button>
      <div className="certhub">
        <section className="certhero">
          <h2>Prava imtihoniga tayyorlov</h2>
          <p>{f.questions} savol, {f.duration} daqiqa. O‘tish uchun kamida {f.pass} ta to‘g‘ri javob kerak. Xato qilgan savolingizda qoidaning o‘zi tushuntiriladi.</p>
          <button className="certstart" disabled={!!busy} onClick={exam}><Play size={18} /> {busy === 'imtihon' ? 'Tayyorlanmoqda…' : 'Sinov imtihonini boshlash'}</button>
        </section>
        <div className="panel">
          <h3>Yo‘l belgilari</h3>
          <p className="muted">Belgini bosing, ma’nosi chiqadi.</p>
          <div className="belgilar">{f.signs.map((s) => <button key={s.sign} aria-pressed={sign === s.sign} aria-label={s.name} onClick={() => setSign(s.sign)}><Belgi nom={s.sign} /></button>)}</div>
          <p className="belgimano" aria-live="polite">{f.signs.filter((s) => s.sign === sign).map((s) => <React.Fragment key={s.sign}><b>{s.name}</b> {s.why}</React.Fragment>)}</p>
        </div>
      </div>
      <h3 className="secthead">Mavzular bo‘yicha mashq</h3>
      <div className="skills" style={{ marginTop: 14 }}>
        {f.topics.map((t, i) => { const [Ic, tone] = LOOK[i] || [CarFront, 'reading']; return (
          <SkillTile key={t} tone={tone} icon={Ic} kicker={`${f.topic_questions} savol`} title={t} facts={[]} busy={busy === t} disabled={!!busy} onClick={() => topic(t)} />
        ); })}
      </div>
      <p className="muted small">Savollarni <a href="https://lex.uz/docs/-5953883" target="_blank" rel="noreferrer">Yo‘l harakati qoidalari</a> asosida o‘zimiz tuzganmiz, ular rasmiy bilet emas. Imtihon tartibini topshirishdan oldin Yo‘l harakati xavfsizligi xizmatidan aniqlang.</p>
    </>
  );
}
