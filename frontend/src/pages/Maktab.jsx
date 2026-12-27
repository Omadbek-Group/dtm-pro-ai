import React from 'react';
import { ArrowLeft, Landmark, Play, Puzzle, School } from 'lucide-react';
import { SkillTile } from './Daraja';

const LOOK = { prezident1: [Landmark, 'reading'], prezident2: [Puzzle, 'listening'], xorazmiy: [School, 'essay'] };
const TARTIB = 'https://ariza.piima.uz/news/prezident-maktablariga-kirish-imtihonlari-qaysi-fanlardan-va-qanday-tartibda-o-tkaziladi';

/* Prezident va al-Xorazmiy maktablariga (5-sinfga) tayyorlov: format tanlanadi, haqiqiy qabul tartibi shu yerda */
export function Maktab({ list, go, busy, onBack }) {
  const start = (m) => go({ kind: 'maktab', subject: m.value, rules: [
    `${m.questions} savol, ${m.duration} daqiqa: ${m.blocks.map((b) => `${b.name} ${b.count} ta`).join(', ')}. Har to‘g‘ri javob 1 ball.`,
    ...(m.value === 'prezident2' ? ['2-bosqich vaqti rasmiy manbalarda har xil yozilgan, shuning uchun bu yerda taxminiy.'] : []),
    'Kalkulyatorsiz yeching. Matematika va mantiqda qog‘oz bilan qalam tayyorlab qo‘ying.'] }, m.value);
  const first = list[0];
  return (
    <>
      <button className="ghost" onClick={onBack}><ArrowLeft size={16} /> Orqaga</button>
      <div className="certhub">
        <section className="certhero">
          <small>4-sinf bitiruvchilari uchun</small>
          <h2>Prezident va al-Xorazmiy maktablari</h2>
          <p>5-sinfga kirish sinovlari uslubidagi testlar: matematika, mantiq va ingliz tili. Har safar boshqa savollar chiqadi, avval ishlanganlari oxiriga qoladi.</p>
          <button className="certstart" disabled={!!busy} onClick={() => start(first)}><Play size={18} /> {busy === first.value ? 'Tayyorlanmoqda…' : 'Birinchi bosqichdan boshlash'}</button>
        </section>
        <div className="skills">
          {list.map((m) => { const [Ic, tone] = LOOK[m.value]; return (
            <SkillTile key={m.value} tone={tone} icon={Ic} kicker={`${m.questions} savol, ${m.duration} daqiqa`} title={m.name} facts={m.blocks.map((b) => `${b.name}: ${b.count}`)} busy={busy === m.value} disabled={!!busy} onClick={() => start(m)} />
          ); })}
        </div>
      </div>
      <div className="panel">
        <h3>Haqiqiy qabul qanday o‘tadi?</h3>
        <p><b>Prezident maktablari.</b> Birinchi bosqichda matematikadan 30 savol: 10 oson, 10 o‘rta, 10 qiyin. Har maktabda 24 o‘rin bor, ikkinchi bosqichga har o‘ringa 20 nafar o‘quvchi o‘tadi. Ikkinchi bosqichda 40 savol tanqidiy fikrlash va masala yechish, 40 savol ingliz tilidan. 2026-yilda arizalar 25-maydan 14-iyungacha olingan, birinchi bosqich 25-iyunda bo‘lgan.</p>
        <p><b>Al-Xorazmiy maktabi.</b> 5-sinfga bir bosqichli test: matematikadan 30 savol (10 tasi mantiq), ingliz tilidan 15 savol, jami 105 daqiqa. 2026-yilda arizalar 15-maydan 4-iyungacha olingan, imtihon iyul boshida bo‘lgan.</p>
        <p>2027-yil sanalari hali e’lon qilinmagan.</p>
        <p className="muted small">Manbalar: <a href={TARTIB} target="_blank" rel="noreferrer">ariza.piima.uz</a>, <a href="https://gov.uz/oz/ima/news/view/181359" target="_blank" rel="noreferrer">gov.uz</a>, <a href="https://talimxabarlari.uz/74421/" target="_blank" rel="noreferrer">talimxabarlari.uz</a>. Bu yerdagi savollarni o‘zimiz tuzganmiz, ular rasmiy variant emas.</p>
      </div>
    </>
  );
}
