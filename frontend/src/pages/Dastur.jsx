import React from 'react';
import { ArrowLeft, Code, Cpu, Database, Gamepad2, Globe, Play, Smartphone } from 'lucide-react';
import { SkillTile } from './Daraja';
import { TopicChips } from './Student';

const IT = 'IT va dasturlash';
/* til: [ikonka, rang, nimaga ishlatiladi] */
const LOOK = {
  Python: [Code, 'reading', 'Sun’iy intellekt, bot'], JavaScript: [Globe, 'writing', 'Sayt va ilovalar'], TypeScript: [Globe, 'listening', 'Katta veb-loyihalar'],
  'HTML va CSS': [Globe, 'essay', 'Sayt ko‘rinishi'], SQL: [Database, 'test', 'Ma’lumotlar bazasi'], Java: [Cpu, 'moslash', 'Bank va server'],
  Kotlin: [Smartphone, 'reading', 'Android ilovalari'], 'C tili': [Cpu, 'essay', 'Qurilma va tizimlar'], 'C++': [Gamepad2, 'listening', 'O‘yin va tez dasturlar'],
  'C# tili': [Gamepad2, 'writing', 'Unity o‘yinlari'], PHP: [Globe, 'test', 'Sayt serveri'], 'Go tili': [Cpu, 'moslash', 'Tez serverlar'],
  Rust: [Cpu, 'essay', 'Xavfsiz tizimlar'], Swift: [Smartphone, 'listening', 'iPhone ilovalari'], Dart: [Smartphone, 'reading', 'Flutter ilovalari'], Ruby: [Code, 'writing', 'Veb-loyihalar'],
};

/* Dasturlash tillari: har til bo‘yicha qisqa test va IT ustoz darsi */
export function Dastur({ f, go, busy, onLearn, onBack }) {
  const start = (s) => go({ kind: 'dastur', subject: s, rules: [
    `${f.questions} savol, ${f.duration} daqiqa. Har to‘g‘ri javob 1 ball, savollar osondan qiyinga qarab boradi.`,
    'Kodni kompyuterda yurgizmasdan, o‘qib javob bering: shunda tilni tushunib o‘rganasiz.'] }, s);
  const first = f.langs[0];
  return (
    <>
      <button className="ghost" onClick={onBack}><ArrowLeft size={16} /> Orqaga</button>
      <div className="certhub">
        <section className="certhero">
          <h2>Dasturlash tillari</h2>
          <p>{f.langs.length} ta til bo‘yicha testlar. Kod nima chiqarishini toping, xatoni ko‘ring, qaysi til nimaga kerakligini bilib oling.</p>
          <button className="certstart" disabled={!!busy} onClick={() => start(first)}><Play size={18} /> {busy === first ? 'Tayyorlanmoqda…' : `${first}: boshlash`}</button>
        </section>
        <div className="panel">
          <h3>IT ustoz bilan noldan o‘rganish</h3>
          <p>Tilni tanlang. AI ustoz doskada kod yozadi, ovoz bilan tushuntiradi va oxirida savol beradi.</p>
          <TopicChips topics={f.langs.map((topic) => ({ subject: IT, topic }))} disabled={!!busy} onPick={onLearn} />
          <p className="muted small">Fanlaringizga «{IT}»ni qo‘shsangiz, AI ustoz sahifasida tayyor Python darslari ham ochiladi.</p>
        </div>
      </div>
      <h3 className="secthead">Testlar</h3>
      <div className="skills" style={{ marginTop: 14 }}>
        {f.langs.map((s) => { const [Ic, tone, about] = LOOK[s] || [Code, 'reading', '']; return (
          <SkillTile key={s} tone={tone} icon={Ic} kicker={`${f.questions} savol, ${f.duration} daqiqa`} title={s} facts={[about]} busy={busy === s} disabled={!!busy} onClick={() => start(s)} />
        ); })}
      </div>
      <p className="muted small">Savollarni o‘zimiz tuzganmiz.</p>
    </>
  );
}
