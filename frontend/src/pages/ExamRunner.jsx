import { FOREIGN_EXAMS, Grip, RichText, SecBand, sk } from '../ui';
import { speller } from '../alifbo';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, Flag, Clock, Send, Cloud, CloudOff, PenLine, Maximize, ShieldAlert, Check, Lock } from 'lucide-react';
import { post, put } from '../api';
import { ListenPlayer, ReadingText } from './English';

const pad = (n) => String(n).padStart(2, '0');
function fmtLeft(ms) {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${pad(Math.floor(s / 3600))}:${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}`;
}

export function enterFullscreen() {
  // true — to‘liq ekran ochildi (yoki allaqachon ochiq); false — brauzer ruxsat bermadi
  try {
    const el = document.documentElement;
    if (document.fullscreenElement) return Promise.resolve(true);
    if (!el.requestFullscreen) return Promise.resolve(false);
    return el.requestFullscreen().then(() => true).catch(() => false);
  } catch { return Promise.resolve(false); }
}
function exitFullscreen() {
  try { if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); } catch { /* */ }
}

const KIND_RULES = {
  dtm: ['90 ta test: majburiy fanlar 10 tadan (1,1 ball), 1-mutaxassislik 30 ta (3,1 ball), 2-mutaxassislik 30 ta (2,1 ball).', 'Vaqt — 3 soat.'],
  ielts: ['Listening → Reading → Writing Task 1 va Task 2. Listening audiosini faqat bir marta tinglash mumkin.', 'Bo‘sh joyga so‘z yoki raqam yoziladigan savollarda imlo muhim, katta-kichik harf farq qilmaydi.', 'Writing: Task 1 — kamida 150 so‘z (~20 daqiqa), Task 2 — kamida 250 so‘z (~40 daqiqa).'],
  cefr: ['Multilevel: Listening (2 marta tinglash mumkin) → Reading → Writing.', 'Writing: Task 1.1 — norasmiy xat (~50 so‘z), Task 1.2 — rasmiy xat (120–150 so‘z), Task 2 — insho (180–200 so‘z).', 'Speaking imtihon topshirilgach, natija sahifasidan boshlanadi.', 'Natija 75 ballik shkalada: B1 ≥ 38, B2 ≥ 51, C1 ≥ 65.'],
  subject: ['Ochiq savolda javobning o‘zi yoziladi: son, so‘z yoki sana.', 'Natija Milliy sertifikat uslubida (Rasch modeli, 75 ball) hisoblanadi.'],
};
// faqat bitta bo‘lim tanlanganda
const PART_RULES = {
  dtm: {
    majburiy: ['Faqat majburiy fanlar: Ona tili, Matematika, O‘zbekiston tarixi — 10 tadan, har biri 1,1 ball (maksimal 33 ball).', 'Vaqt — 60 daqiqa.'],
    fan: ['Bitta fan: DTM uslubidagi 30 ta test, har biri 3,1 ball (maksimal 93 ball).', 'Vaqt — 60 daqiqa.'],
    ikki: ['Ikkita fan, majburiy fanlarsiz: 1-fan 30 ta savol, har biri 3,1 ball; 2-fan 30 ta savol, har biri 2,1 ball (maksimal 156 ball).', 'Vaqt — 2 soat.'],
  },
  ielts: {
    listening: ['Faqat Listening: 4 qism, ~30 daqiqa. Audioni faqat bir marta tinglash mumkin.', 'Bo‘sh joyga so‘z yoki raqam yoziladigan savollarda imlo muhim.'],
    reading: ['Faqat Reading: 3 matn, ~60 daqiqa.', 'Bo‘sh joyga so‘z yoki raqam yoziladigan savollarda imlo muhim.'],
    writing: ['Faqat Writing: Task 1 — kamida 150 so‘z, Task 2 — kamida 250 so‘z. Vaqt — 60 daqiqa.', 'Bahoni o‘qituvchi qo‘yadi; ungacha avtomatik taxmin ko‘rsatiladi.'],
  },
  cefr: {
    listening: ['Faqat Listening (2 marta tinglash mumkin).'],
    reading: ['Faqat Reading.'],
    writing: ['Faqat Writing: Task 1.1 (~50 so‘z), Task 1.2 (120–150 so‘z), Task 2 (180–200 so‘z) — 60 daqiqa.', 'Natija faqat Writing bahosidan: Task 1.1 va 1.2 — 5 balldan, Task 2 — 6 ball, jami 16 ball rasmiy jadval bo‘yicha 75 ballik shkalaga o‘tkaziladi.'],
  },
};

export const MAX_LEAVES = 3;

export function ExamRules({ body, onStart, onCancel }) {
  const [ok, setOk] = useState(false);
  return (
    <div className="modalbg">
      <div className="modal rulesmodal">
        <Grip onClose={onCancel} />
        <ShieldAlert size={30} className="rulesicon" />
        <h2>Imtihon qoidalari</h2>
        <ul className="ruleslist">
          {[...(body.rules || PART_RULES[body.kind]?.[body.part] || KIND_RULES[body.kind] || []), ...(body.notes || [])].map((r) => <li key={r}><Check size={14} /> {r}</li>)}
          {body.certs && Object.keys(body.certs).length > 0 && <li><Check size={14} /> Sertifikatingiz bor fanlardan savol berilmaydi, vaqt ham shunga mos qisqaradi.</li>}
          {body.mock_id && <li><Check size={14} /> Bu rejalashtirilgan mock — faqat bir marta topshiriladi, natija e’lon kuni ochiladi.</li>}
          {body.cost && !body.mock_id && (
            <li className="costline"><Check size={14} /> {body.cost.free ? 'Bu urinish — bepul sinov (hamyondan pul yechilmaydi).'
              : body.cost.price ? `«Boshlash» bosilganda hamyondan ${body.cost.label} yechiladi. Tugallanmagan urinishni davom ettirish bepul.`
              : 'Bu imtihon bepul.'}</li>
          )}
          <li><Check size={14} /> Taymer «Boshlash» bosilgan zahoti ishga tushadi va to‘xtamaydi. Vaqt tugasa ish avtomatik topshiriladi.</li>
          <li><Check size={14} /> Imtihon boshlangach undan faqat «Yakunlash» tugmasi orqali chiqiladi. Sahifa yangilansa yoki qayta kirilsa, imtihon o‘sha joyidan davom etadi.</li>
          <li><Check size={14} /> Imtihon to‘liq ekranda o‘tadi. Boshqa tab, oyna yoki dasturga o‘tish mumkin emas: har bir chiqish qayd etiladi, {MAX_LEAVES}-marta chiqilsa imtihon avtomatik yakunlanadi.</li>
          <li><Check size={14} /> Matnni nusxalash va yozma qismga tashqaridan matn qo‘yish o‘chirilgan.</li>
          <li><Check size={14} /> Javoblar avtomatik saqlanadi — internet uzilsa ham yo‘qolmaydi.</li>
        </ul>
        <label className="agree"><input type="checkbox" checked={ok} onChange={(e) => setOk(e.target.checked)} /> Qoidalar bilan tanishdim, imtihonni mustaqil topshiraman</label>
        <div className="modalbtns">
          <button className="ghost" onClick={onCancel}>Bekor qilish</button>
          <button className="primary" disabled={!ok} onClick={onStart}><Maximize size={15} /> Boshlash</button>
        </div>
      </div>
    </div>
  );
}

/* Fan sertifikatida topshiriq raqami rasmiy tartibda: 33–35 moslashtirish, 36a, 36b … */
function taskNo(attempt, block, q, n) {
  if (attempt.kind === 'daraja' && attempt.subject === 'Koreys tili') return block.questions.indexOf(q) + 1 + (block.section === 'reading' && attempt.pair === 'I' ? 30 : 0);      // TOPIK I o‘qish 31 dan boshlanadi
  const part = attempt.kind === 'subject' && attempt.passages?.[q.passage_id]?.part;
  if (!part || !/^\d+$/.test(part)) return n + 1;
  if (part === '33') return 33 + block.questions.filter((x) => x.passage_id === q.passage_id).findIndex((x) => x.id === q.id);
  return part + (q.prompt.match(/^([ab])\)/)?.[1] || '');
}

export default function ExamRunner({ attempt, onFinish }) {
  const flat = useMemo(() => {
    const out = [];
    attempt.blocks.forEach((b, bi) => b.questions.forEach((q) => out.push({ ...q, block: bi, blockName: b.name, weight: q.ball || b.weight, no: taskNo(attempt, b, q, out.length) })));
    return out;
  }, [attempt]);
  const isCefr = attempt.kind === 'cefr';
  const tasks = attempt.writing_tasks?.length ? attempt.writing_tasks
    : isCefr && ['full', 'writing'].includes(attempt.part || 'full') ? [{ key: 'w1', title: 'Writing', prompt: attempt.writing_prompt, min_words: 150 }] : [];
  const hasWriting = tasks.length > 0;
  const passages = attempt.passages || {};
  const local = `attempt_${attempt.id}`;
  const stored = useMemo(() => {
    try { return JSON.parse(localStorage.getItem(local) || '{}'); } catch { return {}; }
  }, [local]);

  const [answers, setAnswers] = useState({ ...(attempt.answers || {}), ...(stored.answers || {}) });
  const [leaves, setLeaves] = useState(Math.max(attempt.leaves || 0, stored.leaves || 0));
  const [alert, setAlert] = useState('');
  const [fullscreen, setFullscreen] = useState(!!document.fullscreenElement);
  const [away, setAway] = useState(false);   // oynadan chiqildi — qaytmaguncha imtihon yopiq
  const [fsDenied, setFsDenied] = useState(false);   // brauzer to‘liq ekranga ruxsat bermasa — oddiy oynada davom etadi
  const backToExam = () => { setAway(false); enterFullscreen().then((ok) => { if (!ok) setFsDenied(true); }); };
  const [flags, setFlags] = useState(stored.flags || {});
  const [writings, setWritings] = useState(stored.writings || (stored.writing ? { w1: stored.writing } : attempt.writings_draft || {}));
  const latest = useRef({});      // hodisa ishlovchilari uchun eng so‘nggi javoblar
  latest.current = { answers, writings };
  const [idx, setIdx] = useState(0);
  const [onWriting, setOnWriting] = useState(flat.length ? false : (tasks[0]?.key || false));   // false yoki topshiriq kaliti; faqat Writing — darhol
  const [saveState, setSaveState] = useState('saved');
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const offset = useRef(new Date(attempt.server_now).getTime() - Date.now());
  const deadline = new Date(attempt.deadline).getTime();
  const [left, setLeft] = useState(deadline - (Date.now() + offset.current));
  const submitted = useRef(false);

  // localStorage zaxira
  useEffect(() => {
    localStorage.setItem(local, JSON.stringify({ answers, flags, writings, leaves }));
  }, [answers, flags, writings, leaves, local]);

  // haqiqiy imtihon muhiti: boshqa tab / dasturga o‘tish taqiqlangan. Har chiqish qayd etiladi va imtihon
  // to‘siladi; MAX_LEAVES-marta chiqilsa imtihon avtomatik yakunlanadi. To‘liq ekran, nusxalash taqiqi.
  const submitRef = useRef(null);
  useEffect(() => {
    let lastLeave = 0;
    let blurAt = 0;
    const leave = (why) => {
      if (submitted.current || Date.now() - lastLeave < 1500) return;
      lastLeave = Date.now();
      setAway(true);
      // server chiqishlarni o‘zi sanaydi va chegaraga yetganda imtihonni o‘zi yakunlaydi
      post(`/attempts/${attempt.id}/event`, { kind: 'leave', detail: why, ...latest.current })
        .then((r) => { if (r?.finished) submitRef.current?.(); else if (r?.leaves) setLeaves((n) => Math.max(n, r.leaves)); })
        .catch(() => {});
      setLeaves((n) => {
        const k = n + 1;
        if (k >= MAX_LEAVES) setTimeout(() => submitRef.current?.(), 0);
        return k;
      });
    };
    const onVis = () => { if (document.visibilityState === 'hidden') leave('tab'); };
    const onBlur = () => { blurAt = Date.now(); };
    const onFocus = () => { if (blurAt && Date.now() - blurAt > 1500 && lastLeave < blurAt - 1500) leave('blur');   // shu chiqish «tab» sifatida sanalgan bo‘lsa, takrorlanmaydi
      blurAt = 0; };
    const onFs = () => {
      const fs = !!document.fullscreenElement;
      setFullscreen((was) => { if (was && !fs) leave('fullscreen'); return fs; });
    };
    window.addEventListener('focus', onFocus);
    const block = (e) => e.preventDefault();
    document.addEventListener('visibilitychange', onVis);
    window.addEventListener('blur', onBlur);
    document.addEventListener('fullscreenchange', onFs);
    document.addEventListener('contextmenu', block);
    document.addEventListener('copy', block);
    document.addEventListener('cut', block);
    return () => {
      window.removeEventListener('focus', onFocus);
      document.removeEventListener('visibilitychange', onVis);
      window.removeEventListener('blur', onBlur);
      document.removeEventListener('fullscreenchange', onFs);
      document.removeEventListener('contextmenu', block);
      document.removeEventListener('copy', block);
      document.removeEventListener('cut', block);
    };
  }, []);
  useEffect(() => { if (alert) { const t = setTimeout(() => setAlert(''), 7000); return () => clearTimeout(t); } return undefined; }, [alert]);

  // serverga avtomatik saqlash
  const first = useRef(true);
  useEffect(() => {
    if (first.current) { first.current = false; return; }
    setSaveState('saving');
    const t = setTimeout(() => {
      put(`/attempts/${attempt.id}/answers`, { answers, leaves, ...(hasWriting ? { writings } : {}) })
        .then(() => setSaveState('saved'))
        .catch(() => setSaveState('error'));
    }, 1200);
    return () => clearTimeout(t);
  }, [answers, writings, leaves, attempt.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const submit = useCallback(async () => {
    if (submitted.current) return;
    submitted.current = true;
    setBusy(true);
    try {
      const r = await post(`/attempts/${attempt.id}/submit`, hasWriting ? { answers, leaves, writings, writing: writings[tasks[0].key] || null } : { answers, leaves });
      localStorage.removeItem(local);
      exitFullscreen();
      onFinish(r);
    } catch (e) {
      submitted.current = false;
      setErr(e.message);
      setBusy(false);
    }
  }, [answers, writings, leaves, attempt.id, hasWriting, local, onFinish]); // eslint-disable-line react-hooks/exhaustive-deps
  submitRef.current = submit;
  // qayta ochilganda chiqishlar chegarasi allaqachon to‘lgan bo‘lsa — darhol yakunlanadi
  useEffect(() => { if (leaves >= MAX_LEAVES) submitRef.current?.(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // taymer
  useEffect(() => {
    const t = setInterval(() => {
      const l = deadline - (Date.now() + offset.current);
      setLeft(l);
      const m = Math.round(l / 60000);
      if ((m === 10 || m === 5 || m === 1) && Math.abs(l - m * 60000) < 1000) setAlert(`${m} daqiqa qoldi`);
      if (l <= 0) submit();
    }, 1000);
    return () => clearInterval(t);
  }, [deadline, submit]);

  // sahifadan chiqib ketishdan ogohlantirish; brauzerning «Orqaga» tugmasi imtihondan chiqarmaydi
  useEffect(() => {
    const h = (e) => { if (submitted.current) return; e.preventDefault(); e.returnValue = ''; };
    const back = () => {
      if (submitted.current) return;
      window.history.pushState({ exam: attempt.id }, '');
      setAlert('Imtihondan faqat «Yakunlash» tugmasi orqali chiqiladi.');
    };
    window.history.pushState({ exam: attempt.id }, '');
    window.addEventListener('beforeunload', h);
    window.addEventListener('popstate', back);
    return () => { window.removeEventListener('beforeunload', h); window.removeEventListener('popstate', back); };
  }, [attempt.id]);

  const q = flat[idx];
  const pick = (id, v) => setAnswers((a) => ({ ...a, [id]: v }));
  const choose = (letter) => q && pick(q.id, letter);
  // darajali til imtihonida bitta qism (Teil) savollari haqiqiy varaqdagidek birga turadi
  const grouped = attempt.kind === 'daraja';
  const qism = q?.passage_id ? flat.filter((x) => x.block === q.block && x.passage_id === q.passage_id) : q ? [q] : [];
  const group = grouped ? qism : q ? [q] : [];
  const from = flat.indexOf(group[0]);
  const next = from + group.length;
  const prev = grouped && from > 0 ? flat.findIndex((x) => x.block === flat[from - 1].block && x.passage_id === flat[from - 1].passage_id) : from - 1;
  // bir xil variantlar ro‘yxati (moslashtirish) bir marta ko‘rsatiladi, savolda faqat harflar
  const shared = group.length > 1 && group[0].options.length > 3 && group.every((x) => x.options.join('|') === group[0].options.join('|'));
  // variantlar soni qismdan qismga o‘zgaradi: sababi yozilmasa, o‘quvchi buni xato deb o‘ylaydi
  const soni = q?.options.length;
  const shart = soni === 2 && q.passage_id && group.every((x) => x.options.length === 2) ? 'Bu qismda 2 ta javob bor, bittasini tanlang.'
    : soni > 4 && qism.length > 1 && qism.every((x) => x.options.join('|') === q.options.join('|'))
      ? `Moslashtirish: ${q.options[0] === 'A' ? `javoblar matnda A–${q.options.at(-1)} harflari bilan yozilgan, mosini tanlang` : `${qism.length} ta savolga shu ${soni} ta javobdan mosini tanlang`}${soni > qism.length ? `, ${soni - qism.length} tasi ortiqcha` : ''}.` : '';
  useEffect(() => { if (grouped && !onWriting && q) document.getElementById('q' + q.id)?.scrollIntoView({ block: q.id === group[0]?.id ? 'end' : 'center' }); }, [idx, onWriting]); // eslint-disable-line react-hooks/exhaustive-deps
  const yon = useRef(1);      // keyingi savol o‘ngdan, oldingisi chapdan kiradi
  const go = (i) => { yon.current = i < idx ? -1 : 1; setOnWriting(false); setIdx(Math.max(0, Math.min(flat.length - 1, i))); };

  // klaviatura: A–D / 1–4 tanlash, ← → o‘tish
  useEffect(() => {
    const h = (e) => {
      if (onWriting || confirm || ['INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
      const k = e.key.toUpperCase();
      if (grouped && !e.key.startsWith('Arrow')) return;      // bir sahifada bir nechta savol: harf qaysi biriga tegishli ekani noma’lum
      if (!grouped && q?.qtype === 'text') return;
      const n = q?.options.length || 4;
      if (/^[1-9]$/.test(k) && Number(k) <= n) choose(String.fromCharCode(64 + Number(k)));
      else if (/^[A-J]$/.test(k) && k.charCodeAt(0) - 64 <= n) choose(k);
      else if (e.key === 'ArrowRight') go(next);
      else if (e.key === 'ArrowLeft') go(prev);
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  });

  const answered = flat.filter((x) => answers[x.id]).length;
  const unanswered = flat.length - answered;
  const zh = attempt.subject === 'Xitoy tili';
  const topik = attempt.kind === 'daraja' && attempt.subject === 'Koreys tili';
  const unit = zh || topik ? 'belgi' : 'so‘z';      // xitoycha matn hajmi iyerogliflar, TOPIKda hamma belgilar bilan o‘lchanadi
  const wc = (t) => (topik ? (t || '').trim().replace(/\s+/g, ' ').length : zh ? (t?.match(/\p{Script=Han}/gu) || []).length : t && t.trim() ? t.trim().split(/\s+/).length : 0);
  const task = tasks.find((t) => t.key === onWriting);
  const passage = q?.passage_id ? passages[q.passage_id] : null;
  const say = (x) => speller(attempt.blocks[x.block].subject, x);
  const danger = left < 5 * 60 * 1000;
  const section = task ? 'writing' : q && attempt.blocks[q.block].section;
  const lang = FOREIGN_EXAMS.includes(attempt.kind) && attempt.kind !== 'sat' && ['listening', 'reading', 'writing'].includes(section);      // tinglash, o‘qish va yozish — har biri o‘z ko‘rinishida
  const enough = task?.min_words > 0 ? Math.min(100, (wc(writings[task.key]) / task.min_words) * 100) : 0;

  return (
    <div className={'runner noselect' + (lang ? ' at-' + section : '')} translate={FOREIGN_EXAMS.includes(attempt.kind) ? 'no' : undefined}>
      {alert && <div className="examalert"><ShieldAlert size={16} /> {alert}</div>}
      {(away || (!fullscreen && document.fullscreenEnabled && !fsDenied)) && !submitted.current && (
        <div className="lockscreen">
          <div className="lockbox">
            <ShieldAlert size={34} />
            {away ? <>
              <h2>Siz imtihon oynasidan chiqdingiz</h2>
              <p>Imtihon paytida boshqa tab, oyna yoki dasturga o‘tish mumkin emas. Chiqishlar: <b>{Math.min(leaves, MAX_LEAVES)} / {MAX_LEAVES}</b>.
                {leaves < MAX_LEAVES ? ` Yana ${MAX_LEAVES - leaves} marta chiqsangiz, imtihon avtomatik yakunlanadi.` : ' Imtihon yakunlanmoqda…'} Bu o‘qituvchiga ko‘rinadi.</p>
            </> : <>
              <h2>Imtihon to‘liq ekranda o‘tadi</h2>
              <p>Davom etish uchun to‘liq ekranga qayting. To‘liq ekrandan chiqish ham oynadan chiqish hisoblanadi.</p>
            </>}
            {leaves < MAX_LEAVES && (
              <button className="primary" onClick={backToExam}><Maximize size={15} /> Imtihonga qaytish</button>
            )}
          </div>
        </div>
      )}
      <div className="runtop">
        <div>
          <span className="eyebrow">{attempt.mock_id ? 'Rejalashtirilgan mock' : 'Amaliy rejim'}</span>
          <h2>{attempt.title}</h2>
          {attempt.variant_code && <small className="muted">Variant: {attempt.variant_code}</small>}
        </div>
        <div className="runmeta">
          <span className={'save ' + saveState}>
            {saveState === 'error' ? <CloudOff size={15} /> : <Cloud size={15} />}
            {saveState === 'saving' ? 'Saqlanmoqda…' : saveState === 'error' ? 'Saqlanmadi (internet?)' : 'Saqlandi'}
          </span>
          <span className={'timer ' + (danger ? 'danger' : '')}><Clock size={17} /> {fmtLeft(left)}</span>
          <button className="primary" onClick={() => setConfirm(true)} disabled={busy}><Send size={15} /> Yakunlash</button>
        </div>
      </div>

      {flat.length > 0 && <div className="runbar" aria-hidden="true"><i style={{ width: (answered / flat.length) * 100 + '%' }} /></div>}
      <div className="blocktabs">
        {attempt.blocks.map((b, bi) => {
          const firstIdx = flat.findIndex((x) => x.block === bi);
          const cnt = b.questions.filter((x) => answers[x.id]).length;
          return (
            <button key={bi} className={(!onWriting && q?.block === bi ? 'on' : '') + sk(b.section)} onClick={() => go(firstIdx)} disabled={firstIdx < 0}>
              {b.name} <small>{cnt}/{b.questions.length}</small>
            </button>
          );
        })}
        {tasks.map((t) => (
          <button key={t.key} className={(onWriting === t.key ? 'on' : '') + sk('writing')} onClick={() => setOnWriting(t.key)}>
            <PenLine size={13} /> {t.title} <small>{wc(writings[t.key])} {unit}</small>
          </button>
        ))}
      </div>

      <div className="runbody">
        <div className="qpanel">
          {lang && <SecBand section={section} name={task ? undefined : attempt.blocks[q.block].name}>{!task && <span>{attempt.blocks[q.block].questions.filter((x) => answers[x.id]).length} / {attempt.blocks[q.block].questions.length}</span>}</SecBand>}
          {task ? (
            <div className="question big sk-writing">
              <div className="qmeta">
                <span>{task.title}</span>
                <span>{task.minutes ? `Tavsiya: ${task.minutes} daqiqa · ` : ''}{task.min_words > 0 && `kamida ${task.min_words} ${unit} · `}avtomatik taxmin + o‘qituvchi bahosi</span>
              </div>
              <RichText as="div" className="taskprompt" text={task.prompt} />
              <textarea rows={16} dir="auto" value={writings[task.key] || ''} onChange={(e) => setWritings((w) => ({ ...w, [task.key]: e.target.value }))} placeholder={task.max && !task.min_words ? 'Har bir band yechimini ketma-ket yozing: a) … b) …' : 'Javobingizni shu yerga yozing…'}
                spellCheck={false} autoCorrect="off" autoCapitalize="off" onPaste={(e) => { e.preventDefault(); setAlert('Yozma qismga tashqaridan matn qo‘yib bo‘lmaydi — o‘zingiz yozing.'); }} onDrop={(e) => e.preventDefault()} />
              {task.min_words > 0 && <div className="wordbar" aria-hidden="true"><i className={enough === 100 ? 'full' : ''} style={{ width: enough + '%' }} /></div>}
              <div className="formfoot">
                <small className={wc(writings[task.key]) < task.min_words ? 'warn' : ''}>{wc(writings[task.key])}{task.min_words > 0 && ` / ${task.min_words}`} {unit}</small>
                {tasks.indexOf(task) < tasks.length - 1
                  ? <button className="primary" onClick={() => setOnWriting(tasks[tasks.indexOf(task) + 1].key)}>Keyingi topshiriq <ChevronRight size={16} /></button>
                  : <button className="primary" onClick={() => setConfirm(true)}>Yakunlash <Send size={15} /></button>}
              </div>
            </div>
          ) : q ? (
            <div className={'question big' + (passage && passage.section !== 'listening' && passage.body ? ' withpassage' : '') + sk(attempt.blocks[q.block].section)}>
              {passage && passage.section !== 'listening' && <ReadingText key={passage.id} passage={{ ...passage, body: speller(attempt.blocks[q.block].subject, { prompt: passage.body })(passage.body) }} />}
              {passage?.section === 'listening' && <ListenPlayer key={passage.id} passage={passage} storeKey={attempt.id} maxPlays={passage.plays || (attempt.kind === 'ielts' ? 1 : 2)} />}
              <div className="qside">
              <div className="qmeta">
                <span>{attempt.kind === 'subject' ? `${q.no}-topshiriq` : grouped ? `Savollar ${group[0].no}–${group.at(-1).no}` : `Savol ${idx + 1} / ${flat.length}`}</span>
                <span>{q.blockName}{q.ball || q.weight !== 1 ? ` · ${String(q.weight).replace('.', ',')} ball` : ''}{q.level ? ` · ${q.level}` : ''}</span>
              </div>
              <div key={from} className="qslide" style={{ '--yon': yon.current }}>
              {shart && <p className="qshart">{shart}</p>}
              {shared && <ol className="sharedopts">{q.options.map((o, j) => <li key={o}><b>{String.fromCharCode(65 + j)}</b> <RichText text={say(q)(o)} /></li>)}</ol>}
              {group.map((q) => { const cut = ['sat', 'daraja'].includes(attempt.kind) ? q.prompt.lastIndexOf('\n\n') : -1;      // matn oddiy, savolning o‘zi qalin
              return <div key={q.id} id={'q' + q.id} className={grouped ? 'gq' : undefined}>
              {cut > 0 && <RichText as="div" className="qtext" text={(grouped ? `${q.no}. ` : '') + q.prompt.slice(0, cut)} />}
              <RichText as="h3" text={(grouped && cut <= 0 ? `${q.no}. ` : '') + say(q)(cut > 0 ? q.prompt.slice(cut + 2) : q.prompt)} />
              {q.qtype === 'text' ? (
                <input className="gapinput" value={answers[q.id] || ''} maxLength={120} placeholder="Javobni yozing…"
                  onChange={(e) => pick(q.id, e.target.value)} />
              ) : <div className={'options' + (shared ? ' letters' : '')}>
                {q.options.map((opt, j) => {
                  const letter = String.fromCharCode(65 + j);
                  return (
                    <button key={letter} className={'option ' + (answers[q.id] === letter ? 'chosen' : '')} aria-pressed={answers[q.id] === letter} onClick={() => pick(q.id, letter)}>
                      <b>{letter}</b>{!shared && opt !== letter && <RichText text={say(q)(opt)} />}
                    </button>
                  );
                })}
              </div>}
              </div>; })}
              </div>
              <div className="qnav">
                <button className="ghost" onClick={() => go(prev)} disabled={from === 0}><ChevronLeft size={16} /> Oldingi</button>
                {!grouped && <button className={'ghost ' + (flags[q.id] ? 'flagged' : '')} onClick={() => setFlags((f) => ({ ...f, [q.id]: !f[q.id] }))}>
                  <Flag size={15} /> {flags[q.id] ? 'Belgilangan' : 'Keyinroq qaytish'}
                </button>}
                {next < flat.length ? (
                  <button className="primary" onClick={() => go(next)}>{grouped ? 'Keyingi qism' : 'Keyingi'} <ChevronRight size={16} /></button>
                ) : hasWriting ? (
                  <button className="primary" onClick={() => setOnWriting(tasks[0].key)}>Yozma qismga o‘tish <ChevronRight size={16} /></button>
                ) : (
                  <button className="primary" onClick={() => setConfirm(true)}>Yakunlash <Send size={15} /></button>
                )}
              </div>
              {!grouped && <p className="hint">Klaviatura: harf yoki raqam — javob tanlash, ← → — savollar orasida o‘tish.</p>}
              </div>
            </div>
          ) : (
            <p className="muted">Savollar topilmadi.</p>
          )}
        </div>

        <aside className="qgridpanel">
          {flat.length > 0 ? <div className="progress">
            <b>{answered}</b> / {flat.length} javob berildi
            <div className="bar"><i className="good" style={{ width: (answered / Math.max(1, flat.length)) * 100 + '%' }} /></div>
          </div> : <div className="progress"><b>Writing</b> — {tasks.map((t) => `${t.title}: ${wc(writings[t.key])} ${unit}`).join(' · ')}</div>}
          {attempt.blocks.map((b, bi) => (
            <div key={bi} className={'gridblock' + sk(b.section)}>
              <small>{b.name}</small>
              <div className="qgrid">
                {flat.map((x, i) => x.block === bi && (
                  <button key={x.id} onClick={() => go(i)}
                    className={[answers[x.id] && 'done', flags[x.id] && 'flag', !onWriting && (grouped ? i >= from && i < next : i === idx) && 'cur'].filter(Boolean).join(' ')}>
                    {x.no}
                  </button>
                ))}
              </div>
            </div>
          ))}
          {flat.length > 0 && <div className="legend"><span><i className="done" /> javob</span>{!grouped && <span><i className="flag" /> belgilangan</span>}<span><i /> bo‘sh</span></div>}
          {leaves > 0 && <p className="leavesnote"><ShieldAlert size={13} /> Oynadan chiqishlar: {leaves}</p>}
          <p className="lockednote"><Lock size={13} /> Imtihondan faqat «Yakunlash» tugmasi orqali chiqiladi.</p>
        </aside>
      </div>

      {confirm && (
        <div className="modalbg">
          <div className="modal">
            <Grip onClose={() => setConfirm(false)} />
            <h2>Imtihonni yakunlaysizmi?</h2>
            <p>{answered} ta savolga javob berdingiz.{unanswered > 0 && <> <b className="warn">{unanswered} ta savol javobsiz qoldi.</b></>}</p>
            {tasks.filter((t) => !wc(writings[t.key])).map((t) => <p key={t.key} className="warn">{t.title} bo‘sh — u 0 ball deb hisoblanadi.</p>)}
            {attempt.mock_id && <p className="muted">Bu rejalashtirilgan mock — yakunlagandan keyin qayta topshirib bo‘lmaydi. Natija e’lon qilingan kuni ochiladi.</p>}
            {err && <p className="error">{err}</p>}
            <div className="modalbtns">
              <button className="ghost" onClick={() => setConfirm(false)}>Davom etish</button>
              <button className="primary" onClick={submit} disabled={busy}>{busy ? 'Yuborilmoqda…' : 'Ha, yakunlash'}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
