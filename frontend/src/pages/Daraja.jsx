import React, { useState } from 'react';
import { ArrowLeft, BookOpen, Calculator, Headphones, Keyboard, ListChecks, Mic, PenLine, Play, Sparkles } from 'lucide-react';
import { post } from '../api';
import { Badge, Bar, ml75, sk, Table } from '../ui';
import { num } from './English';
import { SpeakingExam } from './Speaking';

const CODE = { 'Ingliz tili': 'en', 'Nemis tili': 'de', 'Xitoy tili': 'zh', 'Turk tili': 'tr', 'Arab tili': 'ar', 'Koreys tili': 'ko' };
/* bo‘lim: [ikonka, o‘zbekcha nomi] */
const SKILL = { listening: [Headphones, 'Tinglash'], reading: [BookOpen, 'O‘qish'], writing: [PenLine, 'Yozish'], speaking: [Mic, 'Gapirish'], test: [ListChecks, 'Variantli'], ochiq: [Keyboard, 'Variantsiz'], verbal: [BookOpen, 'O‘qish va yozish'], math: [Calculator, 'Matematika'] };
const facts = (m) => [m.questions > 0 && `${m.questions} savol`, m.tasks > 0 && `${m.tasks} topshiriq`, `${m.minutes} daqiqa`].filter(Boolean);
const short = (name) => name.replace(/ \(.*/, '');

/* SAT biror fanga bog‘liq emas, hamma o‘quvchiga ko‘rinadi */
function sat(f) {
  const scale = (max) => `Natija ${max / 4}–${max} ballik shkalada, taxminiy: rasmiy jadval har variantda boshqacha.`;
  const math = ['Mathda ayrim savollarning javobi yoziladi: 5, 3/4 yoki 0.75 ko‘rinishida. Savollar kalkulyatorsiz yechiladi, oddiy kalkulyatordan foydalansa ham bo‘ladi.'];
  const common = ['Savollar ingliz tilida. Ularni o‘zimiz tuzganmiz, matnlardagi odamlar va tadqiqotlar o‘ylab topilgan.', 'Haqiqiy SATda 2-modul qiyinligi 1-modul natijasiga bog‘liq bo‘ladi, bu yerda ikkala modul bir xil qiyinlikda. Vaqt umumiy, modullar orasida qaytish mumkin.'];
  const about = (p) => `${p.name}: 2 modul, ${p.questions} savol, ${p.minutes} daqiqa.`;
  return { id: 'sat', name: 'SAT', range: '400–1600', skills: f.parts.map((p) => p.name), options: [{ value: '', title: 'SAT', minutes: f.duration, off: !f.available,
    rule: scale(1600) + ' Har bo‘lim 200–800 ball. Savollarni o‘zimiz tuzganmiz, ular rasmiy variant emas.', full: { kind: 'sat', part: 'full', rules: [...f.parts.map(about), ...math, ...common, scale(1600)] },
    modules: f.parts.map((p) => ({ ...p, off: !f.available, note: '800 ball', body: { kind: 'sat', part: p.value, rules: [about(p), ...(p.value === 'math' ? math : []), ...common, scale(800)] } })) }] };
}

/* Fanning sertifikatlari bir xil ko‘rinishda: { id, name, range, options: [{ value, title, full, minutes, rule, modules }] } */
export function programs(subject, f) {
  if (subject === 'SAT') return [sat(f.sat)];
  const daraja = f.daraja.langs.find((l) => l.value === subject && l.levels.length);
  const cefr = f.cefr.langs.find((l) => l.value === subject);
  const fan = f.subject.subjects.find((s) => s.value === subject);
  const out = [];
  if (daraja) {
    const [first, last] = [daraja.levels[0], daraja.levels.at(-1)];
    out.push({ id: 'daraja', name: first.name.replace(/ \S+$/, ''), range: subject === 'Koreys tili' ? '1–6-bosqich' : first === last ? first.name : `${first.value}–${last.value}`, skills: last.modules.map((m) => short(m.name)), ask: `Qaysi ${daraja.levels[0].bosqich ? 'bosqichga' : 'darajaga'} tayyorlanyapsiz?`, options: daraja.levels.flatMap((lv) => {
      const body = { kind: 'daraja', subject, pair: lv.value };
      const about = (m) => `${m.name}: ${m.parts} qism, ${facts(m).join(', ')}, ${m.max} ball.`;
      const plays = 'Har bir audio rasmiy imtihondagidek 1 yoki 2 marta tinglanadi, necha marta ekani yozib qo‘yilgan.';
      const written = lv.modules.filter((m) => m.value !== 'speaking');
      const option = { value: lv.value, title: lv.name, minutes: lv.minutes, rule: lv.rule, level: lv,
        full: { ...body, part: 'full', rules: [...written.map(about), plays, ...(lv.modules.length > written.length ? ['Gapirish qismi imtihon topshirilgach, natija sahifasidan boshlanadi.'] : []), lv.rule] },
        modules: lv.modules.map((m) => ({ ...m, tasks: m.value === 'speaking' ? 0 : m.tasks, note: `${m.max} ball`,
          body: m.value !== 'speaking' && { ...body, part: m.value, rules: [about(m), ...(m.value === 'listening' ? [plays] : []), lv.rule] } })) };
      /* TOPIKda bitta imtihon bir nechta bosqich beradi: o‘quvchi bosqichni tanlaydi, shu imtihon ochiladi */
      return lv.bosqich ? lv.bosqich.map(([need, b]) => ({ ...option, value: String(b), title: `${b}-bosqich`, about: `${lv.name} imtihonidan kamida ${need} ball kerak` })) : option;
    }) });
  }
  if (cefr) {
    const body = { kind: 'cefr', subject };
    out.push({ id: 'cefr', name: 'Multilevel', range: 'B1–C1', skills: cefr.skills, options: [{ value: '', title: 'Multilevel', minutes: cefr.duration, off: !cefr.available, full: { ...body, part: 'full' },
      rule: 'Natija 75 ballik shkalada: B1 uchun 38, B2 uchun 51, C1 uchun 65 ball kerak.', modules: [
        { value: 'listening', name: cefr.skills[0], questions: 35, minutes: 45, off: !cefr.available, body: { ...body, part: 'listening' } },
        { value: 'reading', name: cefr.skills[1], questions: 35, minutes: 60, off: !cefr.available, body: { ...body, part: 'reading' } },
        { value: 'writing', name: cefr.skills[2], tasks: 3, minutes: 60, body: { ...body, part: 'writing' } },
        { value: 'speaking', name: cefr.skills[3], minutes: 12 }] }] });
  }
  if (cefr && subject === 'Ingliz tili' && f.ielts) {
    const n = (x) => Math.min(40, f.ielts[x]);
    out.push({ id: 'ielts', name: 'IELTS', range: '0–9', skills: cefr.skills.slice(0, 3), ask: 'Qaysi modul kerak?', options: f.ielts.modules.map((m) => {
      const body = { kind: 'ielts', subject: m.value };
      return { value: m.label, title: `IELTS ${m.label}`, minutes: f.ielts.duration, off: !f.ielts.available, full: { ...body, part: 'full' }, rule: 'Natija 0–9 band shkalasida. IELTS Speaking bu yerda hozircha yo‘q.', modules: [
        { value: 'listening', name: 'Listening', questions: n('listening'), minutes: 30, off: !f.ielts.listening, body: { ...body, part: 'listening' } },
        { value: 'reading', name: 'Reading', questions: n('reading'), minutes: 60, off: !f.ielts.reading, body: { ...body, part: 'reading' } },
        { value: 'writing', name: 'Writing', tasks: 2, minutes: 60, body: { ...body, part: 'writing' } }] };
    }) });
  }
  if (fan) {
    const body = { kind: 'subject', subject };
    const scale = 'Natija Rasch modeli bo‘yicha 75 ballik shkalada: C ≥ 46, C+ ≥ 50, B ≥ 55, B+ ≥ 60, A ≥ 65, A+ ≥ 70.';
    const open = 'Ochiq savolda javobning o‘zi yoziladi: son, so‘z yoki sana.';
    const essay = 'Yozma qismga darhol taxminiy baho chiqadi, keyin o‘qituvchi tekshiradi.';
    const has = (p) => fan.parts.some((x) => x.part === p);
    out.push({ id: 'fan', name: 'Milliy sertifikat', range: 'C–A+', skills: fan.parts.map((p) => p.name), options: [{ value: '', title: 'Milliy sertifikat', minutes: fan.duration, off: !fan.available, rule: 'Sertifikat uchun 75 balldan kamida 46 ball (C daraja) kerak. Eng yuqorisi A+: 70 balldan.',
      full: { ...body, part: 'full', rules: [`${fan.sections.map((x) => `${short(x.name)}: ${x.count} ta`).join(' · ')}. Vaqt: ${fan.duration} daqiqa.`,
        ...(has('ochiq') ? [open] : []), ...(has('writing') ? [essay + ' Yakuniy ball test va yozma qism o‘rtachasi.'] : []), scale] },
      modules: fan.parts.map((p) => ({ value: p.part, name: p.name, [p.part === 'test' || p.part === 'reading' ? 'questions' : 'tasks']: p.count, minutes: p.minutes, off: !fan.available,
        body: { ...body, part: p.part, rules: [`${p.name}: ${p.count} ta, ${p.minutes} daqiqa. Rasmiy imtihonda qismlarga alohida vaqt berilmaydi, bu mashq uchun ulush.`,
          ...(p.part === 'ochiq' ? [open] : p.part === 'writing' ? [essay] : []), scale] } })) }] });
  }
  return out;
}

/* Rangli kartochka: bosilsa o‘sha bo‘lim yoki test boshlanadi */
export function SkillTile({ tone, icon: Ic, kicker, title, facts, busy, disabled, onClick }) {
  return (
    <button className={'skill sk-' + tone} disabled={disabled} onClick={onClick}>
      <Ic className="skillart" size={104} strokeWidth={1.4} aria-hidden="true" />
      <small>{kicker}</small>
      <b>{title}</b>
      <span>{busy ? 'Tayyorlanmoqda…' : facts.filter(Boolean).map((x) => <em key={x}>{x}</em>)}</span>
      <i><Play size={17} /></i>
    </button>
  );
}

/* Fan bosilganda ochiladi: sertifikat (va daraja) tanlanadi, keyin to‘liq imtihon yoki bitta bo‘lim */
export function CertHub({ subject, list, cost, go, busy, onSpeak, onBack }) {
  const [id, setId] = useState(list[0].id);
  const prog = list.find((p) => p.id === id);
  const key = `dtm_${id}_${subject}`;
  const [picked, setPicked] = useState({});
  const saved = picked[id] ?? localStorage.getItem(key);
  const opt = prog.options.length === 1 ? prog.options[0] : prog.options.find((o) => o.value === saved);
  const choose = (v) => { setPicked({ ...picked, [id]: v }); localStorage.setItem(key, v); };
  const price = (body) => { const c = cost(body.kind, body.part); return c && <small className={'btnprice' + (c.short ? ' short' : '')}> · {c.label}</small>; };
  const speaking = opt?.modules.find((m) => m.value === 'speaking');
  return (
    <>
      <button className="ghost" onClick={onBack}><ArrowLeft size={16} /> Orqaga</button>
      <div className="certhub">
        <section className="certhero">
          <small>{subject === 'SAT' ? 'Chet el universitetlari uchun' : subject}</small>
          <h2>{opt ? opt.title : prog.name}</h2>
          {list.length > 1 && <div className="certtabs" role="group" aria-label="Sertifikat">{list.map((p) => <button key={p.id} aria-pressed={p.id === id} onClick={() => setId(p.id)}>{p.name}</button>)}</div>}
          {prog.options.length > 1 && <>
            {!opt && <p>{prog.ask}</p>}
            <div className="certlevels" role="group" aria-label="Daraja">{prog.options.map((o) => <button key={o.value} aria-pressed={o === opt} onClick={() => choose(o.value)}>{o.value}</button>)}</div>
          </>}
          {opt && <>
            <div className="certline" aria-hidden="true">{opt.modules.map((m) => <i key={m.value} className={'sk-' + m.value} style={{ flexGrow: m.minutes }} />)}</div>
            <p>{opt.minutes} daqiqa{speaking && `, keyin ${speaking.minutes} daqiqa gapirish`}</p>
            {opt.about && <p>{opt.about}</p>}
            <button className="certstart" disabled={!!busy || opt.off} onClick={() => go(opt.full, 'full')}><Play size={18} /> {busy === 'full' ? 'Tayyorlanmoqda…' : 'To‘liq imtihon'}{busy !== 'full' && price(opt.full)}</button>
          </>}
        </section>
        {opt && (
          <div className="skills">
            {opt.modules.map((m) => { const [Ic, uz] = SKILL[m.value]; const c = m.body && cost(m.body.kind, m.body.part); return (
              <SkillTile key={m.value} tone={m.value} icon={Ic} kicker={uz} title={short(m.name)} facts={[...facts(m), m.note, c?.price > 0 && c.label]}
                busy={busy === m.value} disabled={!!busy || m.off} onClick={() => (m.body ? go(m.body, m.value) : onSpeak({ lang: subject, level: opt.level?.value, title: opt.title }))} />
            ); })}
          </div>
        )}
      </div>
      {opt && <p className="certrule">{opt.rule}</p>}
    </>
  );
}

export function DarajaSpeaking({ lang, level = '', title, notify, onBack }) {
  return (
    <div translate="no">
      <button className="ghost" onClick={onBack}><ArrowLeft size={16} /> Orqaga</button>
      <SpeakingExam notify={notify} lang={CODE[lang]} level={level} title={title} />
    </div>
  );
}

/* Natija: har bo‘lim o‘z rasmiy ballida va o‘tish chegarasi bilan */
export function DarajaResult({ report, breakdown }) {
  const by = Object.fromEntries(breakdown.map((b) => [b.section, b]));
  return (
    <div className="panel">
      <h3>Bo‘limlar bo‘yicha natija</h3>
      <Table className="compact">
        <thead><tr><th>Bo‘lim</th><th>To‘g‘ri</th><th>Ball</th><th style={{ width: '35%' }}></th></tr></thead>
        <tbody>
          {report.modules.map((m) => { const b = by[m.module]; return (
            <tr key={m.module} className={sk(m.module)}>
              <td><b className="skname">{b?.name || { listening: 'Tinglash', reading: 'O‘qish', writing: 'Yozish', speaking: 'Gapirish' }[m.module]}</b> {b?.auto && <Badge color="amber">taxminiy</Badge>}</td>
              <td>{b?.total ? `${b.correct} / ${b.total}` : '—'}</td>
              <td>{m.ball == null ? 'topshirilmagan' : <><b>{num(m.ball)}</b> / {num(m.max)}{m.grade && <small className="muted"> · {m.grade}</small>}</>}</td>
              <td>{m.ball != null && <Bar value={m.ball} max={m.max} />}</td>
            </tr>
          ); })}
        </tbody>
      </Table>
      <p className="muted small">{report.rule}</p>
    </div>
  );
}

/* Yozma ishni AI rasmiy mezonlar bilan bir marta baholaydi */
export function AiWriting({ result, setResult, notify }) {
  const [busy, setBusy] = useState(false);
  if (!result.ai_writing) return null;
  const check = async () => {
    setBusy(true);
    try { setResult(await post(`/attempts/${result.id}/ai-writing`)); } catch (e) { notify(e.message, true); setBusy(false); }
  };
  return (
    <div className="pendingbox aicheck">
      <span>Hozirgi yozma ball faqat hajmi va tuzilishiga qarab qo‘yilgan. AI matnni o‘qib, imtihon mezonlari bo‘yicha ball qo‘yadi va xatolarni ko‘rsatadi.</span>
      <button className="primary" disabled={busy} onClick={check}><Sparkles size={15} /> {busy ? 'Tekshirilmoqda, bir daqiqagacha…' : 'AI tekshirsin'}</button>
    </div>
  );
}

export function Fixes({ mistakes, tips }) {
  return (
    <>
      {mistakes?.map((m) => <div className="spkfix" key={m.said + m.correct}><s>{m.said}</s><b>{m.correct}</b><small className="muted">{m.why}</small></div>)}
      {tips?.length > 0 && <ul className="tips">{tips.map((t) => <li key={t}>{t}</li>)}</ul>}
    </>
  );
}

export const bigResult = (r) => (r.daraja ? num(r.score) : ['dtm', 'ielts', 'sat', 'quiz', 'olimp', 'maktab', 'dastur', 'prava'].includes(r.kind) ? num(r.score) : ml75(r.percent));
