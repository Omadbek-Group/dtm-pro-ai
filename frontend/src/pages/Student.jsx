import React, { useEffect, useRef, useState } from 'react';
import {
  Briefcase, MessagesSquare, Plane, ClipboardList, Languages, FlaskConical, Dna, Trophy, Hourglass, Flame, PenLine, Play, Check, Paperclip, X,
  Building2, BookOpen, CarFront, ChevronDown, UserRound, UserCheck, GraduationCap, Send, ExternalLink, RefreshCw, Wallet, Gift, Sigma, Atom, Landmark, ArrowRight, ArrowUpRight, Clock, Globe, Scale, SignalLow, SignalMedium, SignalHigh, Code, Puzzle, Medal, Lightbulb,
} from 'lucide-react';

const SUBJECT_ICON = {
  Kimyo: [FlaskConical, 'orange'], Biologiya: [Dna, 'green'], Matematika: [Sigma, 'indigo'], Fizika: [Atom, 'purple'],
  'IT va dasturlash': [Code, 'indigo'], Mantiq: [Puzzle, 'purple'], 'Tanqidiy fikrlash': [Lightbulb, 'orange'],
  SAT: [GraduationCap, 'indigo'], Tarix: [Landmark, 'orange'], Geografiya: [Globe, 'teal'], Huquqshunoslik: [Scale, 'purple'], 'Rus tili': [Languages, 'purple'], 'Ona tili': [BookOpen, 'green'],
  'Ingliz tili': [Languages, 'red'], 'Nemis tili': [Languages, 'orange'], 'Xitoy tili': [Languages, 'red'], 'Koreys tili': [Languages, 'indigo'], 'Arab tili': [Languages, 'green'], 'Turk tili': [Languages, 'teal'],
};
/* tillar bir xil belgida chalkashadi: fan ro‘yxatida har biri o‘z harfi bilan */
const LANG_LETTER = { 'Ingliz tili': 'A', 'Xitoy tili': '文', 'Koreys tili': '한', 'Arab tili': 'ع', 'Rus tili': 'Я', 'Nemis tili': 'Ä', 'Turk tili': 'Ş' };
import { AutoEstimate, num, WritingFiles, readFile } from './English';
import { CertHub, DarajaSpeaking, SkillTile, programs } from './Daraja';
import { Olimp } from './Olimp';
import { Dastur } from './Dastur';
import { Prava } from './Prava';
import { Owl } from './Board';
import { CertForm, isLang } from './Admission';
import { GoalCard, GoalPick, LEVELS, PURPOSES } from './Goal';
import { YilTugma } from './Yilnoma';
import { call, del, post, put, inApp } from '../api';
import { slideDown } from '../motion';
import { Badge, Bar, Empty, fmtDate, fmtMoney, Grip, levelTone, KIND, STATE, PART_LABEL, ml75, Sheet, Table } from '../ui';

export function PairSelect({ pairs, value, onChange }) {
  const dirs = pairs.filter((p) => p.group === 'direction');
  const other = pairs.filter((p) => p.group !== 'direction');
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)}>
      <optgroup label="Oliy ta’lim yo‘nalishlari">
        {dirs.map((p) => <option key={p.value} value={p.value} disabled={!p.available}>{p.directions.join(' / ')} — {p.label}{p.available ? '' : ' (savollar yetarli emas)'}</option>)}
      </optgroup>
      {other.length > 0 && <optgroup label="Rasmiy yo‘nalishi yo‘q juftliklar (mashq uchun)">{other.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}</optgroup>}
    </select>
  );
}

const PURPOSE_ICON = { dtm: ClipboardList, ish: Briefcase, muloqot: MessagesSquare, sayohat: Plane, oqish: GraduationCap };
const LEVEL_ICON = { 1: SignalLow, 2: SignalMedium, 3: SignalHigh };
const MANDATORY = ['Ona tili', 'Matematika', 'Tarix'];

/* O‘quvchining bitta yoki ikkita fani; birinchisi — hozir ochiq turgani */
const mySubjects = (u) => [u.study_subject, u.study_subject2].filter(Boolean);

/* Tanlov katagi: ichida oddiy radio yoki belgi katagi, shuning uchun klaviatura va ekran o‘quvchi bilan ham ishlaydi */
function Pick({ type = 'radio', name, checked, onChange, icon: Icon, title, sub }) {
  return (
    <label className="pick">
      <input type={type} name={name} checked={checked} onChange={onChange} />
      <i><Icon size={20} /></i><span><b>{title}</b>{sub && <small>{sub}</small>}</span><Check className="tick" size={18} />
    </label>
  );
}

/* O‘quvchi: fan → o‘quv markazi → o‘qituvchi tanlovi */
export function ChoiceModal({ user, onSaved, onClose }) {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const setup = user.needs_setup;
  const [step, setStep] = useState(0);      // yangi o‘quvchi: 0 — fan, 1 — daraja (bosilishi bilan saqlanadi)
  const [f, setF] = useState({ goal: user.goal || null, level: user.study_level, lang_goal: user.lang_goal, mode: user.center_id ? 'center' : 'solo', center_id: user.center_id || '', subjects: mySubjects(user), teachers: { [user.study_subject]: user.teacher_id, [user.study_subject2]: user.teacher2_id } });
  useEffect(() => {
    call('/choices').then(setD).catch((e) => setErr(e.message));
  }, []);
  const teachersOf = (s) => (d?.teachers || []).filter((t) => t.subject === s && t.center_id === Number(f.center_id));
  // boshqa markaz tanlansa, eski o‘qituvchi o‘z-o‘zidan bekor bo‘ladi
  const teacherOf = (s) => (f.mode === 'center' && teachersOf(s).find((t) => t.id === f.teachers[s])?.id) || null;
  // uchinchi fan bosilsa ikkinchisining o‘rniga o‘tadi: qolgan fanlar xiralashib, bosilmay qolmaydi
  const toggle = (s) => setF({ ...f, subjects: f.subjects.includes(s) ? f.subjects.filter((x) => x !== s) : [...f.subjects.slice(0, 1), s] });
  const lang = f.subjects.find((s) => s === 'Rus tili' || isLang(s));      // til tanlansa maqsadi ham so‘raladi
  // tanlov o‘zgarsa eski «tanlang» xatosi yo‘qoladi
  useEffect(() => { if (d) setErr(''); }, [f]); // eslint-disable-line react-hooks/exhaustive-deps
  const save = async (e, level = f.level) => {
    e.preventDefault();
    const solo = f.mode === 'solo';
    if (!solo && !f.center_id) { setErr('O‘quv markazini tanlang'); return; }
    if (f.goal === undefined) { setErr('Yo‘nalishni ham tanlang yoki «Hali bilmayman»ni belgilang'); return; }
    const [subject, subject2 = ''] = f.subjects;
    if (!subject) { setErr('Fan tanlang'); return; }
    if (setup && !level) { setErr(''); setStep(1); return; }
    if (!level) { setErr('Darajangizni tanlang'); return; }
    if (lang && !setup && !f.lang_goal) { setErr(`${lang}ni nima uchun o‘rganishingizni tanlang`); return; }
    setBusy(true); setErr('');
    try {
      const r = await put('/me/choice', { ...(lang && f.lang_goal && { lang_goal: f.lang_goal }), goal: f.goal, level, subject, subject2, center_id: solo ? null : Number(f.center_id), teacher_id: teacherOf(subject), teacher2_id: teacherOf(subject2) });
      onSaved(r.user, r.message);
    } catch (er) { setErr(er.message); }
    setBusy(false);
  };
  // yangi o‘quvchidan faqat fan va daraja so‘raladi, bular yopiq turadi
  const more = d && (
    <details className="certs" open={!setup}>
      <summary>Universitet, o‘quv markazi yoki guruh parolim bor</summary>
      <GroupCode user={user} onJoined={(u, msg) => { setF({ ...f, mode: 'center', center_id: u.center_id, subjects: mySubjects(u), teachers: { [u.study_subject]: u.teacher_id, [u.study_subject2]: u.teacher2_id } }); onSaved(u, msg); }} />
      <GoalPick value={f.goal} subjects={d.subjects.map((s) => s.value)} onChange={(goal) => setF({ ...f, goal, subjects: goal ? goal.pair.split('|') : f.subjects })} />
      <fieldset className="picks">
        <legend className="sr">Mustaqil yoki o‘quv markazida</legend>
        <Pick name="mode" icon={UserRound} title="Mustaqil" sub="Umumiy testlar va mocklar" checked={f.mode === 'solo'} onChange={() => setF({ ...f, mode: 'solo' })} />
        <Pick name="mode" icon={Building2} title="O‘quv markazida" sub="Markazim mocklari va o‘qituvchim ham qo‘shiladi" checked={f.mode === 'center'} onChange={() => setF({ ...f, mode: 'center' })} />
      </fieldset>
      {f.mode === 'center' && <fieldset className="picks">
        <legend>O‘quv markazim</legend>
        {d.centers.map((c) => (
          <Pick key={c.id} name="center" icon={Building2} title={c.name} sub={c.city}
            checked={String(f.center_id) === String(c.id)} onChange={() => setF({ ...f, center_id: String(c.id) })} />
        ))}
      </fieldset>}
      {f.mode === 'center' && f.center_id && f.subjects.map((s) => (
        <fieldset className="picks" key={s}>
          <legend>{s} o‘qituvchim</legend>
          {teachersOf(s).length ? (
            <>
              {teachersOf(s).map((t) => (
                <Pick key={t.id} name={'teacher ' + s} icon={UserCheck} title={t.name} sub="Natijalaringizni ko‘radi, yozma ishni tekshiradi"
                  checked={teacherOf(s) === t.id} onChange={() => setF({ ...f, teachers: { ...f.teachers, [s]: t.id } })} />
              ))}
              <Pick name={'teacher ' + s} icon={GraduationCap} title="Hozircha o‘qituvchisiz" checked={!teacherOf(s)} onChange={() => setF({ ...f, teachers: { ...f.teachers, [s]: null } })} />
            </>
          ) : <p className="muted">Bu fandan markazda hali o‘qituvchi yo‘q. Keyin tanlasangiz ham bo‘ladi.</p>}
        </fieldset>
      ))}
    </details>
  );
  return (
    <div className="modalbg">
      <form className={'modal choicemodal' + (setup ? ' setup' : '')} onSubmit={save}>
        {!setup && <Grip onClose={onClose} />}
        <h2>{!setup ? 'Universitet, daraja va fanlar' : step ? `${f.subjects.join(' va ')}: darajangiz?` : 'Qaysi fandan tayyorlanasiz?'}</h2>
        <p className="muted">{setup && !step ? 'Bitta yoki ikkitasini bosing.' : 'Keyin istalgan payt almashtirasiz.'}</p>
        {!d && !err && <p className="muted">Yuklanmoqda…</p>}
        {d && setup && step === 1 && LEVELS.map(([v, title, sub]) => { const Ic = LEVEL_ICON[v]; return (
          <button key={v} type="button" className="pick" disabled={busy} onClick={(e) => save(e, v)}><i><Ic size={20} /></i><span><b>{title}</b><small>{sub}</small></span><ArrowRight size={18} /></button>
        ); })}
        {d && !(setup && step) && (
          <>
            {!setup && more}
            <fieldset className="picks tiles3">
              <legend className={setup ? 'sr' : ''}>Fanlarim: bitta yoki ikkitasini tanlang</legend>
              {d.subjects.map((s) => (
                <Pick key={s.value} type="checkbox" name="subject" icon={(SUBJECT_ICON[s.value] || [ClipboardList])[0]} title={s.label}
                  checked={f.subjects.includes(s.value)} onChange={() => toggle(s.value)} />
              ))}
            </fieldset>
            {!setup && lang && <fieldset className="picks">
              <legend>{lang}ni nima uchun o‘rganasiz?</legend>
              {PURPOSES.map(([v, title, sub]) => <Pick key={v} name="lang_goal" icon={PURPOSE_ICON[v]} title={title} sub={sub} checked={f.lang_goal === v} onChange={() => setF({ ...f, lang_goal: v })} />)}
            </fieldset>}
            {!setup && <fieldset className="picks">
              <legend>Hozirgi darajam</legend>
              {LEVELS.map(([v, title, sub]) => <Pick key={v} name="level" icon={LEVEL_ICON[v]} title={title} sub={sub} checked={f.level === v} onChange={() => setF({ ...f, level: v })} />)}
            </fieldset>}
            {setup && more}
          </>
        )}
        {err && <p className="error" role="alert" ref={(el) => el?.scrollIntoView({ block: 'center' })}>{err}</p>}
        <div className="modalbtns">
          {!setup && <button type="button" className="ghost" onClick={onClose}>Bekor qilish</button>}
          {setup && step === 1 && <button type="button" className="ghost" disabled={busy} onClick={() => setStep(0)}>{busy ? 'Saqlanmoqda…' : 'Orqaga'}</button>}
          {!(setup && step) && <button className="primary" disabled={busy || !d || (setup && !f.subjects.length)}>{busy ? 'Saqlanmoqda…' : setup ? 'Davom etish' : 'Saqlash'}</button>}
        </div>
      </form>
    </div>
  );
}

/* Ustoz bergan parol: markaz, o‘qituvchi va fan o‘zi tanlanadi */
function GroupCode({ user, onJoined }) {
  const [code, setCode] = useState('');
  const [err, setErr] = useState('');
  const join = async () => {
    if (!code.trim()) { setErr('Guruh parolini yozing'); return; }
    setErr('');
    try { const r = await post('/me/group', { code }); setCode(''); onJoined(r.user, r.message); } catch (e) { setErr(e.message); }
  };
  return (
    <div className="groupjoin">
      <label htmlFor="guruh-paroli">Guruh paroli {user.group_name && <small className="muted">Hozirgi guruhingiz: <b>{user.group_name}</b></small>}</label>
      <div>
        <input id="guruh-paroli" value={code} maxLength={20} autoComplete="off" autoCapitalize="characters" translate="no" placeholder="Ustozingiz bergan parol" onChange={(e) => setCode(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); join(); } }} />
        <button type="button" className="ghost" onClick={join}>Guruhga kirish</button>
      </div>
      {err && <p className="error" role="alert">{err}</p>}
    </div>
  );
}

/* Butun sayt shu fanga moslashadi */
export function SubjectSwitch({ user, onSaved, notify }) {
  const [d] = useLoad(() => call('/choices'));
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const box = useRef(null);
  useEffect(() => { if (open) box.current.showModal(); }, [open]);
  const close = () => slideDown(box.current?.firstElementChild, () => box.current?.close());
  const mine = mySubjects(user);
  const now = user.study_subject;
  const change = async (subject) => {
    if (subject !== now) {
      setBusy(true);
      try { onSaved(await put('/me/subject', { subject })); } catch (er) { notify(er.message, true); }
      setBusy(false);
    }
    close();
  };
  const look = (s) => SUBJECT_ICON[s] || [ClipboardList, 'indigo'];
  const NowIcon = look(now)[0];
  // o‘z fanlari tepada
  const list = d ? [...mine.map((s) => d.subjects.find((x) => x.value === s) || { value: s, label: s }), ...d.subjects.filter((s) => !mine.includes(s.value))] : [];
  return (
    <>
      <button type="button" className="subjswitch" aria-haspopup="dialog" disabled={!d} onClick={() => setOpen(true)}>
        <NowIcon size={18} /><span>Fanim</span><b>{now}</b><ChevronDown size={18} />
      </button>
      {open && (
        <dialog ref={box} className="modalbg" aria-labelledby="qaysifan" onClose={() => setOpen(false)} onClick={(e) => { if (e.target === box.current) close(); }}>
          <div className="modal subjsheet">
            <h2 id="qaysifan">Qaysi fan?</h2>
            <button type="button" className="iconbtn" aria-label="Yopish" onClick={close}><X size={20} /></button>
            <Grip onClose={() => box.current?.close()} />
            <div className="subjrows">
              {list.map(({ value, label }) => { const [Ic, tone] = look(value); return (
                <button key={value} type="button" aria-pressed={value === now} disabled={busy} onClick={() => change(value)}>
                  <i className={tone} aria-hidden="true">{LANG_LETTER[value] || <Ic size={22} />}</i><b>{label}</b><u>{value === now && <Check size={15} strokeWidth={3} />}</u>
                </button>
              ); })}
            </div>
          </div>
        </dialog>
      )}
    </>
  );
}

/* Mavzu tugmalari: bosilsa AI ustoz shu mavzuni doskada tushuntiradi */
export function TopicChips({ topics, disabled, onPick }) {
  return (
    <div className="topics">
      {topics.map((t) => (
        <button key={`${t.subject}-${t.topic}`} className={t.wrong ? 'bad' : ''} disabled={disabled} onClick={() => onPick(t)}>
          {t.topic}{t.wrong > 0 && <small>{t.wrong} ta xato</small>}
        </button>
      ))}
    </div>
  );
}

const mockMatches = (m, user) => m.registered || mySubjects(user).some((s) => (m.subjects || []).includes(s)); // yozilgan mocki fan almashsa ham ko‘rinib tursin

export function useLoad(fn, deps = []) {
  const [data, setData] = useState(null);
  const [err, setErr] = useState('');
  // xato bosh oynada ham ko‘rinadi: sahifa «Yuklanmoqda…»da jim qolib ketmasin
  const reload = () => fn().then(setData).catch((e) => { setErr(e.message); window.dispatchEvent(new CustomEvent('load-error', { detail: e.message })); });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { reload(); }, deps);
  return [data, reload, err, setData];
}

export function StudentHome({ user, nav, onChoose, onLearn }) {
  const subj = user.study_subject;
  const [sum] = useLoad(() => call('/me/summary'));
  const [mocks] = useLoad(() => call('/mocks').then(freeInApp));
  const [tutor] = useLoad(() => call('/lessons'));
  const [wrong] = useLoad(() => call('/me/mistakes').catch(() => null));      // kanal obunasi yo‘q bo‘lsa qator chiqmaydi
  const open = (mocks || []).filter((m) => (m.state === 'open' || m.state === 'upcoming') && mockMatches(m, user)).slice(0, 3);
  const last = sum?.trend?.at(-1);
  const next = tutor?.lessons.find((l) => l.open && (l.percent ?? 0) < tutor.pass_percent);
  // havola akkauntni botga ulaydi, shuning uchun quiz natijasi aynan shu o‘quvchiga yoziladi
  const tgQuiz = async () => {
    try { window.open((await post('/me/telegram/link', {})).url, '_blank', 'noopener'); } catch (e) { window.dispatchEvent(new CustomEvent('load-error', { detail: e.message })); }
  };

  return (
    <>
      <div className="tiles">
        <button className="tile tiletest" onClick={() => nav('exams')}>
          <small><ClipboardList size={17} /> {subj}</small>
          <b>Imtihonlar</b>
          <span>Test yeching, natija darrov chiqadi</span>
          <i className="go"><Play size={18} /></i>
        </button>
        <button className="tile tileai" onClick={() => nav('speaking')}>
          <small><GraduationCap size={17} /> {next ? 'Keyingi dars' : 'Ovozli darslar'}</small>
          <b>AI ustoz</b>
          <span>{tutor && !tutor.enabled ? 'Tez orada ishga tushadi' : next ? next.title : 'Istalgan mavzuni doskada tushuntiradi'}</span>
          <Owl size={92} />
        </button>
      </div>
      {/* hali test yechmagan o‘quvchiga bo‘sh ko‘rsatkichlar chiqmaydi */}
      {sum?.attempts > 0 && <section className="ringcard">
        <div className="ring" style={{ '--p': sum?.average ?? 0 }}>
          <b>{sum?.average != null ? Math.round(sum.average) + '%' : '—'}</b><small>o‘rtacha</small>
        </div>
        <ul>
          <li><ClipboardList size={18} /><span><b>{sum?.attempts ?? '…'}</b><small>yechilgan test</small></span></li>
          <li><Trophy size={18} /><span><b>{last ? Math.round(last.percent) + '%' : '—'}</b><small>oxirgi natija</small></span></li>
          <li><Flame size={18} /><span><b>{sum ? `${sum.streak.days} kun` : '…'}</b><small>{!sum || sum.streak.today ? 'ketma-ket mashq' : sum.streak.days ? 'bugun ham mashq qiling' : 'bugundan boshlang'}</small></span></li>
          {sum?.awaiting_results > 0 && <li><Hourglass size={18} /><span><b>{sum.awaiting_results}</b><small>natija kutilmoqda</small></span></li>}
        </ul>
      </section>}
      {wrong?.left > 0 && (
        <button className="quizrow" onClick={() => nav('mistakes')}><RefreshCw size={20} /><span><b>Xatolarim: {wrong.left} ta savol</b>Xato qilgan savollaringizni qayta ishlang</span><ArrowUpRight size={18} /></button>
      )}
      {!window.TelegramWebviewProxy && (
        <button className="quizrow" onClick={tgQuiz}><Send size={20} /><span><b>Telegram’da quiz</b>Botda 10 ta savol, natijasi shu yerda ham chiqadi</span><ArrowUpRight size={18} /></button>
      )}

      <GoalCard user={user} nav={nav} onChoose={onChoose} />

      {tutor?.enabled && tutor.weak.length > 0 && (
        <div className="panel">
          <h3>Testda xato qilgan mavzularingiz</h3>
          <p className="muted">Mavzuni bosing, AI ustoz uni boshidan tushuntiradi.</p>
          <TopicChips topics={tutor.weak.map((t) => ({ ...t, subject: subj }))} onPick={onLearn} />
        </div>
      )}

      {open.length > 0 && <section className="mocksec">
        <div className="panelhead"><h3>Yaqin mocklar</h3><button className="link" onClick={() => nav('exams')}>Barchasi</button></div>
          <div className="ticketrow">
            {open.map((m) => (
              <article className="ticket" key={m.id}>
                <div>
                  <p className="chips"><Badge color={STATE[m.state][1]}>{m.registered ? (m.paid ? 'Yozilgansiz' : 'To‘lov kutilmoqda') : STATE[m.state][0]}</Badge><span><Clock size={14} /> {m.duration} daqiqa</span></p>
                  <h4>{m.title}</h4>
                  <p className="muted">{fmtDate(m.starts_at)}<br />Natija: {fmtDate(m.results_at)}</p>
                </div>
                <div className="tear"><b>{fmtMoney(m.price)}</b><button className="primary" onClick={() => nav('exams')}>Ochish <ArrowUpRight size={17} /></button></div>
              </article>
            ))}
          </div>
      </section>}

      {sum?.trend?.length > 1 && (
        <div className="panel">
          <h3>So‘nggi natijalar dinamikasi</h3>
          <div className="trend">
            {sum.trend.map((t) => (
              <div key={t.id} className="trendbar" title={`${t.title}: ${t.percent}%`}>
                <i style={{ height: Math.max(4, t.percent) + '%' }} />
                <small>{Math.round(t.percent)}</small>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="mysetup">
        <div><BookOpen size={18} /><span>{user.study_subject2 ? 'Fanlarim' : 'Fanim'}</span><b>{mySubjects(user).join(', ')}</b></div>
        <div><UserCheck size={18} /><span>O‘qituvchim</span><b>{[user.teacher_name, user.teacher2_name].filter(Boolean).join(', ') || 'tanlanmagan'}</b></div>
        <div><Building2 size={18} /><span>O‘quv markazi</span><b>{user.center_name || (user.solo ? 'Mustaqil' : '—')}</b></div>
        <button className="ghost sm" onClick={onChoose}>O‘zgartirish</button>
      </div>
      <YilTugma user={user} nav={nav} onLearn={onLearn} />
    </>
  );
}

const IT = 'IT va dasturlash';
const freeInApp = (mocks) => (inApp ? mocks.filter((m) => !m.price || m.paid) : mocks);      // ilovada to‘lov yo‘q

/* Har fanga faqat o‘ziga mos imtihonlar chiqadi */
export function ExamsPage({ startExam, openAttempt, notify, user, nav, onLearn }) {
  const subj = user.study_subject;
  const subjs = mySubjects(user);
  const [f] = useLoad(() => call('/formats'));
  const [w, reloadW] = useLoad(() => call('/wallet'));
  // narx yorlig‘i: bepul / bepul sinov / X so‘m
  const cost = (kind, part = 'full') => {
    if (!w) return null;
    if (!w.practice_paid) return { label: 'bepul', price: 0 };
    const p = w.prices[kind] || {};
    const price = (['ielts', 'cefr', 'dtm', 'daraja', 'sat'].includes(kind)) ? (p[part] ?? p.full) : p.full;
    if (!price) return { label: 'bepul', price: 0 };
    if (w.free_left > 0) return { label: 'bepul sinov', price: 0, free: true };
    return { label: fmtMoney(price), price, short: w.balance < price };
  };
  const [pick, setPick] = useState('');
  // sertifikat tayyorlovi ochilgan fan; botdagi «IT ustoz va testlar» tugmasi dasturlash bo‘limini ochadi
  const [open, setOpen] = useState(() => ['dastur', 'prava'].find((x) => new URLSearchParams(window.location.search).get('open') === x) || null);
  const [speak, setSpeak] = useState(null);          // sertifikatning gapirish qismi: { lang, level, title }
  const [busy, setBusy] = useState('');
  const [certs, setCerts] = useState(() => { try { return JSON.parse(localStorage.getItem('dtm_certs')) || {}; } catch { return {}; } });
  const saveCerts = (v) => { setCerts(v); localStorage.setItem('dtm_certs', JSON.stringify(v)); };
  const go = async (body, key) => { setBusy(key); await startExam({ ...body, cost: cost(body.kind, body.part) }); setBusy(''); reloadW(); };

  if (!f) return <p className="muted">Yuklanmoqda…</p>;
  const show = (set, v) => { set(v); window.scrollTo(0, 0); };
  if (speak) return <DarajaSpeaking {...speak} notify={notify} onBack={() => show(setSpeak, null)} />;
  if (open === 'olimp') return <Olimp f={f.olimp} mine={subjs} go={go} busy={busy} onBack={() => show(setOpen, null)} />;
  if (open === 'prava') return <Prava f={f.prava} go={go} busy={busy} onBack={() => { window.history.replaceState(null, '', window.location.pathname); show(setOpen, null); }} />;
  if (open === 'dastur') return <Dastur f={f.dastur} go={go} busy={busy} onLearn={onLearn} onBack={() => { window.history.replaceState(null, '', window.location.pathname); show(setOpen, null); }} />;
  if (open) return <CertHub subject={open} list={programs(open, f)} cost={cost} go={go} busy={busy} onSpeak={(v) => show(setSpeak, v)} onBack={() => show(setOpen, null)} />;
  const isEng = subjs.includes('Ingliz tili');
  const part = (v) => f.dtm.parts.find((x) => x.value === v);
  const size = (p) => [`${p.questions} savol`, p.duration >= 120 ? p.duration / 60 + ' soat' : p.duration + ' daqiqa', `${String(p.max_score).replace('.', ',')} ball`];
  // to‘liq DTM: tanlangan fan qatnashgan yo‘nalishlar; majburiy fan har qanday yo‘nalishda bor
  const mine = f.dtm.pairs.filter((p) => subjs.some((s) => p.value.split('|').includes(s)));
  const pairs = mine.some((p) => p.available) ? mine : subjs.some((s) => MANDATORY.includes(s)) ? f.dtm.pairs : [];
  // ikkala fan qatnashgan yo‘nalish; ochiq turgan fan 1-mutaxassislik (3,1 ball) bo‘lgani afzal
  // ikkala fan: avval rasmiy yo‘nalishi bor tartib, keyin o‘quvchi tanlagan tartib
  const twos = subjs[1] ? pairs.filter((p) => p.available && subjs.every((s) => p.value.split('|').includes(s))) : [];
  const chosen = twos.find((p) => p.value === subjs.join('|'));
  const both = (chosen?.group === 'direction' && chosen) || twos.find((p) => p.group === 'direction') || chosen || twos[0];
  const pair = pick || (pairs.find((p) => p.available && p.value === user.goal?.pair) || both || pairs.find((p) => p.available && p.group === 'direction' && p.value.split('|')[0] === subj) || pairs.find((p) => p.available))?.value;
  // faqat tanlangan yo‘nalish fanlariga tegishli sertifikatlar yuboriladi, qolganlari eslab qolinadi
  const inPair = ([s]) => [...(pair || '').split('|'), ...MANDATORY].includes(s);
  const myCerts = Object.fromEntries(Object.entries(certs).filter(inPair));
  const others = Object.fromEntries(Object.entries(certs).filter((e) => !inPair(e)));
  const look = (s) => (SUBJECT_ICON[s] || [ClipboardList])[0];
  const single = (s) => f.dtm.single_subjects.some((x) => x.value === s);
  const inDtm = (s) => single(s) || !f.olimp.subjects.includes(s);      // mantiq, tanqidiy fikrlash va IT DTM fanlari ro‘yxatida yo‘q
  const tone = (s) => (s === subjs[0] ? 'reading' : s === subjs[1] ? 'listening' : 'test');      // fan rangi kartochkada va vaqt chizig‘ida bir xil
  const fullCost = cost('dtm', 'full');
  const dtmTile = (key, body, rest) => {
    const c = cost('dtm', body.part);
    return <SkillTile key={key} {...rest} facts={[...size(part(body.part)), c?.price > 0 && c.label]} busy={busy === key} disabled={!!busy} onClick={() => go({ kind: 'dtm', ...body }, key)} />;
  };
  return (
    <>
      {w?.practice_paid && !inApp && (
        <div className="walletstrip">
          <span><Wallet size={16} /> Hamyon: <b>{Number(w.balance).toLocaleString('ru-RU').replace(/,/g, ' ')} so‘m</b></span>
          {w.free_left > 0 && <span className="freechip"><Gift size={14} /> {w.free_left} ta bepul sinov</span>}
          <span className="muted">Test narxi boshlanganda hamyondan yechiladi.</span>
          <button className="primary sm" onClick={() => nav('wallet')}>Hamyonni to‘ldirish</button>
        </div>
      )}
      <div className="examgrid">
        {[subj, ...(subj === 'Ingliz tili' ? ['SAT'] : [])].map((s) => { const Ic = look(s); const list = programs(s, f); return list.length > 0 && (
          <div className="ticket lead opens" key={s}>
            <div>
              <h3>{s}</h3>
              <p className="certnames">{s === 'SAT' ? 'Chet el universitetlari uchun' : list.map((p) => p.name).join(' va ')}</p>
              <p className="small">{list[0].skills.join(' · ')}</p>
              <Ic className="ghosticon" size={88} />
            </div>
            <div className="tear"><b>{list[0].range}</b><button className="primary" onClick={() => show(setOpen, s)}>Tayyorlanish <ArrowUpRight size={17} /></button></div>
          </div>
        ); })}
        {!inDtm(subj) && subj !== IT && <div className="ticket lead opens">
          <div>
            <h3>Olimpiada</h3>
            <p className="certnames">Mantiq va tanqidiy fikrlash</p>
            <p className="small">{f.olimp.questions} savol · {f.olimp.duration} daqiqa · oylik reyting</p>
            <Medal className="ghosticon" size={88} />
          </div>
          <div className="tear"><b>{f.olimp.max_score} ball</b><button className="primary" onClick={() => show(setOpen, 'olimp')}>Qatnashish <ArrowUpRight size={17} /></button></div>
        </div>}
        {subj === IT && <div className="ticket lead opens">
          <div>
            <h3>Dasturlash tillari</h3>
            <p className="certnames">Python, JavaScript, C++ va yana {f.dastur.langs.length - 3} ta til</p>
            <p className="small">Test va IT ustoz darslari</p>
            <Code className="ghosticon" size={88} />
          </div>
          <div className="tear"><b>{f.dastur.questions} savol</b><button className="primary" onClick={() => show(setOpen, 'dastur')}>Boshlash <ArrowUpRight size={17} /></button></div>
        </div>}
      </div>

      {isLang(subj) && programs(subj, f).length > 0 && (
        <p className="muted small">Sertifikatlarning rasmiy namunalari: {subj === 'Nemis tili' && <><a href="https://www.goethe.de/de/spr/prf/ueb.html" target="_blank" rel="noreferrer">Goethe-Institut</a>{', '}</>}{subj === 'Xitoy tili' && <><a href="https://www.chinesetest.cn" target="_blank" rel="noreferrer">HSK</a>{', '}</>}{subj === 'Koreys tili' && <><a href="https://www.topik.go.kr" target="_blank" rel="noreferrer">TOPIK</a>{', '}</>}<a href="https://gov.uz/oz/uzbmb/sections/view/49518" target="_blank" rel="noreferrer">Bilim va malakalarni baholash agentligi</a>. Savollarni o‘zimiz tuzganmiz, ular rasmiy variant emas.</p>
      )}

      {subjs.some(inDtm) && <>
      <h3 className="secthead">DTM testlari</h3>
      {subjs.filter((s) => inDtm(s) && !single(s)).map((s) => (
        <div className="info slim" key={s}><div><b>{s} bo‘yicha DTM savollari hali yuklanmagan</b><p>O‘qituvchingiz savollarni qo‘shishi bilan test shu yerda ochiladi. Hozircha AI ustoz bilan o‘rganing.</p></div></div>
      ))}
      <div className="certhub">
        {pair && (
          <section className="certhero">
            <small>Haqiqiy imtihondagidek</small>
            <h2>To‘liq DTM</h2>
            <div className="certline" aria-hidden="true"><i className="sk-writing" style={{ flexGrow: 30 }} />{pair.split('|').map((s) => <i key={s} className={'sk-' + tone(s)} style={{ flexGrow: 30 }} />)}</div>
            <p>{size(part('full')).join(' · ')}</p>
            <label className="certfield">Yo‘nalish
              <PairSelect pairs={pairs} value={pair} onChange={setPick} />
            </label>
            <details className="certs">
              <summary>Sertifikatim bor{Object.keys(myCerts).length > 0 && ` (${Object.keys(myCerts).length} ta)`}</summary>
              <p>Sertifikati bor fandan savol berilmaydi, balli sertifikatdan olinadi.</p>
              <CertForm pair={pair} value={myCerts} onChange={(v) => saveCerts({ ...others, ...v })} />
            </details>
            <button className="certstart" disabled={!!busy} onClick={() => go({ kind: 'dtm', pair, part: 'full', certs: myCerts }, 'full')}>
              <Play size={18} /> {busy === 'full' ? 'Tayyorlanmoqda…' : 'Boshlash'}{fullCost && busy !== 'full' && <small className={'btnprice' + (fullCost.short ? ' short' : '')}> · {fullCost.label}</small>}
            </button>
          </section>
        )}
        <div className="skills">
          {subjs[1] && subjs.every(single) && dtmTile('ikki', { part: 'ikki', pair: subjs.join('|'), notes: f.dtm.pairs.some((p) => p.group === 'direction' && p.value === subjs.join('|')) ? [] : ['Rasmiy ro‘yxatda bu juftlik bilan yo‘nalish yo‘q, test mashq uchun.'] }, { tone: 'test', icon: ClipboardList, kicker: 'Ikki fan birga', title: subjs.join(' + ') })}
          {subjs.filter(single).map((s) => dtmTile('fan ' + s, { part: 'fan', subject: s, notes: ['Arab tili', 'Turk tili'].includes(s) ? [`Kirish imtihonida ${s.toLowerCase()} testi borligini hujjat topshirishdan oldin agentlikdan aniqlang.`] : isLang(s) ? ['Haqiqiy DTMdagidek: tinglash, yozish va gapirish yo‘q.'] : [] }, { tone: tone(s), icon: look(s), kicker: 'Bitta fan', title: s }))}
          {dtmTile('majburiy', { part: 'majburiy' }, { tone: 'writing', icon: Landmark, kicker: 'Hamma uchun', title: 'Majburiy fanlar' })}
          <SkillTile tone="essay" icon={PenLine} kicker="Alohida mashq" title="Yozma ish" facts={isEng ? ['Writing, insho,', 'esse'] : ['Insho, esse,', 'masala yechimi']} disabled={!!busy} onClick={() => nav('writing')} />
        </div>
      </div>
      </>}
      <h3 className="secthead">Haydovchilik guvohnomasi</h3>
      <div className="examgrid pravagrid">
        <div className="ticket lead opens">
          <div>
            <h3>Prava</h3>
            <p className="certnames">Yo‘l belgilari va harakat qoidalari</p>
            <p className="small">{f.prava.questions} savol · {f.prava.duration} daqiqa · {f.prava.topics.length} ta mavzu</p>
            <CarFront className="ghosticon" size={88} />
          </div>
          <div className="tear"><b>{f.prava.pass}/{f.prava.questions}</b><button className="primary" onClick={() => show(setOpen, 'prava')}>Tayyorlanish <ArrowUpRight size={17} /></button></div>
        </div>
      </div>
      <StudentMocks startExam={startExam} openAttempt={openAttempt} notify={notify} user={user} nav={nav} />
    </>
  );
}

export function RankingModal({ mockId, onClose, openAttempt }) {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => { call(`/mocks/${mockId}/ranking`).then(setD).catch((e) => setErr(e.message)); }, [mockId]);
  return (
    <div className="modalbg" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal widemodal">
        <Grip onClose={onClose} />
        <h2>Reyting{d && ': ' + d.mock.title}</h2>
        {err && <p className="error">{err}</p>}
        {d && (d.rows.length ? (
          <div className="tablewrap">
            <Table>
              <thead><tr><th>#</th><th>O‘quvchi</th><th>Guruh</th><th>Ball</th><th>Foiz</th><th>Daraja</th><th>Rasch (75)</th>{openAttempt && <th></th>}</tr></thead>
              <tbody>
                {d.rows.map((r) => (
                  <tr key={r.id} className={r.me ? 'me' : ''}>
                    <td><b>{r.rank <= 3 ? ['🥇', '🥈', '🥉'][r.rank - 1] : r.rank}</b></td>
                    <td>{r.name}{r.me && ' (siz)'}</td>
                    <td>{r.group_name || '—'}</td>
                    <td>{['cefr', 'subject'].includes(d.mock.kind) ? <><b>{ml75(r.percent)}</b> / 75</> : <><b>{String(r.score).replace('.', ',')}</b> / {String(r.max_score).replace('.', ',')}</>}</td>
                    <td>{num(r.foiz)}%</td>
                    <td><Badge color={levelTone(d.mock.kind, r.level)}>{r.level}</Badge></td>
                    <td>{r.rasch_ball != null && d.mock.kind === 'subject' ? <><b>{String(r.rasch_ball).replace('.', ',')}</b> <Badge color="teal">{r.rasch_grade}</Badge></> : '—'}</td>
                    {openAttempt && <td><button className="link" onClick={() => { onClose(); openAttempt(r.id); }}>Ko‘rish</button></td>}
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        ) : <Empty>Hali hech kim topshirmagan.</Empty>)}
        <div className="modalbtns"><button className="ghost" onClick={onClose}>Yopish</button></div>
      </div>
    </div>
  );
}

function StudentMocks({ startExam, openAttempt, notify, user, nav }) {
  const [mocks, reload] = useLoad(() => call('/mocks').then(freeInApp));
  const [rank, setRank] = useState(null);
  const register = async (m) => {
    try { notify((await post(`/mocks/${m.id}/register`)).message); reload(); } catch (e) { notify(e.message, true); }
  };
  const pay = async (m) => {
    if (!window.confirm(`«${m.title}» uchun hamyondan ${fmtMoney(m.price)} yechilsinmi?`)) return;
    try { notify((await post(`/mocks/${m.id}/pay`)).message); reload(); } catch (e) { notify(e.message, true); if (e.status === 402) nav?.('wallet'); }
  };
  if (!mocks) return null;
  const shown = mocks.filter((m) => mockMatches(m, user));
  if (!shown.length) return null;
  return (
    <section className="mocksec">
      <h3>Rejalashtirilgan mocklar</h3>
      <p className="muted">Rejalashtirilgan mocklar bir marta topshiriladi. Natija va reyting “Natija e’lon qilinadi” sanasida ochiladi.</p>
      <div className="mocklist">
        {shown.map((m) => {
          const done = m.attempt?.status === 'submitted';
          const inprog = m.attempt?.status === 'in_progress';
          return (
            <div className="mockitem" key={m.id}>
              <div className="mihead">
                <Badge color={KIND[m.kind].color}>{KIND[m.kind].label}</Badge>{m.part_label && m.part !== 'full' && <> <Badge color="amber">{m.part_label}</Badge></>}
                <Badge color={STATE[m.state][1]}>{STATE[m.state][0]}</Badge>
              </div>
              <h3>{m.title}</h3>
              <dl>
                <dt>Boshlanadi</dt><dd>{fmtDate(m.starts_at)}</dd>
                <dt>Tugaydi</dt><dd>{fmtDate(m.ends_at)}</dd>
                <dt>Natija e’lon qilinadi</dt><dd><b>{fmtDate(m.results_at)}</b></dd>
                <dt>Davomiyligi</dt><dd>{m.duration} daqiqa</dd>
                <dt>Narxi</dt><dd>{fmtMoney(m.price)}</dd>
              </dl>
              <div className="miactions">
                {done ? (
                  <>
                    <span className="okline"><Check size={15} /> Topshirdingiz</span>
                    <button className="ghost sm" onClick={() => openAttempt(m.attempt.id)}>Natija</button>
                    {m.state === 'results' && <button className="ghost sm" onClick={() => setRank(m.id)}>Reyting</button>}
                  </>
                ) : !m.registered ? (
                  m.state === 'waiting_results' || m.state === 'results'
                    ? <span className="muted">Muddati tugagan</span>
                    : <button className="primary sm" onClick={() => register(m)}>Ro‘yxatdan o‘tish</button>
                ) : !m.paid ? (
                  m.state === 'waiting_results' || m.state === 'results'
                    ? <span className="muted">Muddati tugagan</span>
                    : <><button className="primary sm" onClick={() => pay(m)}><Wallet size={14} /> Hamyondan to‘lash · {fmtMoney(m.price)}</button>
                      <small className="muted">yoki administratorga naqd to‘lang</small></>
                ) : m.state === 'upcoming' ? (
                  <span className="okline"><Check size={15} /> Yozilgansiz — {fmtDate(m.starts_at)} da ochiladi</span>
                ) : m.state === 'open' ? (
                  <button className="primary sm" onClick={() => startExam({ mock_id: m.id, kind: m.kind, part: m.part, rules: m.source && m.kind === 'dtm' && m.part === 'fan' ? ['O‘qituvchi tuzgan test. Har savolning bali savol ustida yozilgan.', 'Vaqt — 60 daqiqa.'] : undefined })}><Play size={14} /> {inprog ? 'Davom ettirish' : 'Boshlash'}</button>
                ) : <span className="muted">Muddati tugagan</span>}
              </div>
            </div>
          );
        })}
      </div>
      {rank && <RankingModal mockId={rank} onClose={() => setRank(null)} />}
    </section>
  );
}

/* Ota-ona hisoboti: o‘quvchi havolani o‘zi yuboradi va istagan payt to‘xtatadi */
function ParentReport({ notify }) {
  const [d, reload] = useLoad(() => call('/me/parents'));
  if (!d?.url) return null;
  const text = 'DTM PRO AI dagi natijalarimni kuzatib borish uchun havolani bosing va «Start»ni bosing:';
  const stop = async () => {
    if (!window.confirm('Hisobot to‘xtatilsinmi? Eski havola ham ishlamay qoladi.')) return;
    try { notify((await del('/me/parents')).message); reload(); } catch (e) { notify(e.message, true); }
  };
  return (
    <div className="panel">
      <h3>Ota-onamga hisobot</h3>
      <p className="muted">{d.parents.length ? <>Hisobot oladi: <b>{d.parents.join(', ')}</b>. Har yakshanba kechqurun Telegram’ga keladi.</>
        : 'Havolani ota-onangizga yuboring. Ular har yakshanba natijalaringiz hisobotini Telegram’da oladi.'}</p>
      <div className="filters">
        <a className="primary sm btnlink" href={`https://t.me/share/url?url=${encodeURIComponent(d.url)}&text=${encodeURIComponent(text)}`} target="_blank" rel="noopener noreferrer"><Send size={15} /> Telegram’da yuborish</a>
        {d.parents.length > 0 && <button className="ghost sm" onClick={stop}>To‘xtatish</button>}
      </div>
    </div>
  );
}

export function MyResults({ openAttempt, resume, user, notify, nav }) {
  const [every] = useLoad(() => call('/me/attempts'));
  const [all, setAll] = useState(false);
  const mine = every?.filter((r) => mySubjects(user).some((s) => r.subjects.includes(s)));
  const rows = all ? every : mine;
  if (!rows) return <p className="muted">Yuklanmoqda…</p>;
  const best = rows.filter((r) => r.percent != null && !r.hidden && r.status !== 'in_progress').sort((a, b) => b.foiz - a.foiz)[0];
  return (
    <>
    {best && <Sheet text={Math.round(best.foiz) + '%'} label={`Eng yaxshi natijangiz: ${best.title}`} value={fmtDate(best.submitted_at, false)} />}
    <div className="panel">
      <div className="panelhead">
        <h3>{all ? 'Hamma fanlar' : mySubjects(user).join(', ')}</h3>
        {every.length > mine.length && <button className="link" onClick={() => setAll(!all)}>{all ? 'Faqat o‘z fanlarim' : `Boshqa fanlardan yana ${every.length - mine.length} ta`}</button>}
      </div>
      {!rows.length && <Empty>Bu fandan hali test yechmagansiz. <button className="link" onClick={() => nav('exams')}>Birinchi testni ishlash</button></Empty>}
      {rows.length > 0 && <div className="tablewrap">
        <Table>
          <thead><tr><th>Imtihon</th><th>Sana</th><th>Natija</th><th>Daraja</th><th></th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td><b>{r.title}</b><br /><small className="muted">{r.mock_id ? 'Rejalashtirilgan mock' : 'Amaliy'}</small></td>
                <td>{fmtDate(r.submitted_at || r.started_at)}</td>
                <td>
                  {r.status === 'in_progress' ? <Badge color="amber">Davom etmoqda</Badge>
                    : r.hidden ? <span className="muted">E’lon: {fmtDate(r.results_at)}{r.estimate && <><br />Taxminiy Rasch: <b>{String(r.estimate.ball).replace('.', ',')}</b> / 75 ({r.estimate.grade})</>}</span>
                      : <div className="cellbar"><b>{['dtm', 'sat', 'olimp', 'maktab', 'dastur', 'prava'].includes(r.kind) ? `${String(r.score).replace('.', ',')} / ${String(r.max_score).replace('.', ',')}` : r.kind === 'ielts' ? `Band ${String(r.score).replace('.', ',')}` : ['cefr', 'subject'].includes(r.kind) ? `${ml75(r.percent)} / 75` : num(r.foiz) + '%'}</b>{r.kind === 'subject' && <span className="muted">{num(r.foiz)}%</span>}<Bar value={r.foiz} /></div>}
                </td>
                <td>{r.level && !r.hidden ? <Badge color={levelTone(r.kind, r.level)}>{r.level}</Badge> : '—'}</td>
                <td>
                  {r.status === 'in_progress'
                    ? <button className="primary sm" onClick={() => resume(r.id)}>Davom ettirish</button>
                    : <button className="ghost sm" onClick={() => openAttempt(r.id)}>{r.hidden ? 'Holat' : 'Tahlil'}</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </Table>
      </div>}
    </div>
    <ParentReport notify={notify} />
    </>
  );
}

const SUBJECTS = [['Ona tili', 'Ona tili'], ['Adabiyot', 'Adabiyot'], ['Ingliz tili', 'Ingliz tili'], ['Tarix', 'Tarix'],
  ['Matematika', 'Matematika'], ['Fizika', 'Fizika'], ['Kimyo', 'Kimyo'], ['Biologiya', 'Biologiya']];

function WritingPractice({ notify, onSent }) {
  const [prompts] = useLoad(() => call('/writing/prompts'));
  const [pid, setPid] = useState('');
  const [text, setText] = useState('');
  const [started, setStarted] = useState(null);
  const [now, setNow] = useState(Date.now());
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState(null);
  useEffect(() => { if (!started) return undefined; const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, [started]);
  const p = (prompts || []).find((x) => x.id === pid);
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  const el = started ? Math.floor((now - started) / 1000) : 0;
  const over = p && el > p.minutes * 60;
  const groups = Array.from(new Set((prompts || []).map((x) => x.group)));
  const send = async () => {
    setBusy(true);
    try {
      const r = await post('/writings', { subject: 'Ingliz tili', title: p.prompt, body: text, exam: p.exam, task: p.task, min_words: p.min_words });
      setRes(r.auto); setText(''); setStarted(null); notify(r.message); onSent();
    } catch (e) { notify(e.message, true); }
    setBusy(false);
  };
  return (
    <div className="panel">
      <h3>Writing mashqi (IELTS / Multilevel)</h3>
      <p className="muted">Topshiriqni tanlang — taymer ishga tushadi. Yozib bo‘lgach darhol taxminiy band / ball va maslahatlar chiqadi, so‘ng o‘qituvchi tekshiradi.</p>
      <div className="form narrow">
        <label>Topshiriq<select value={pid} onChange={(e) => { setPid(e.target.value); setStarted(e.target.value ? Date.now() : null); setRes(null); }}>
          <option value="">— tanlang —</option>
          {groups.map((g) => (
            <optgroup key={g} label={g}>
              {prompts.filter((x) => x.group === g).map((x) => <option key={x.id} value={x.id}>{x.prompt.split('\n')[0].slice(0, 90)}…</option>)}
            </optgroup>
          ))}
        </select></label>
        {p && (
          <>
            <RichTextBox text={p.prompt} />
            <textarea rows={14} value={text} onChange={(e) => setText(e.target.value)} placeholder="Write your answer here…" spellCheck={false}
              onPaste={(e) => { e.preventDefault(); notify('Mashqda matnni o‘zingiz yozing — tashqaridan qo‘yib bo‘lmaydi.', true); }} />
            <div className="formfoot">
              <small className={words < p.min_words ? 'warn' : ''}>{words} / {p.min_words} so‘z · <span className={over ? 'warn' : ''}>{String(Math.floor(el / 60)).padStart(2, '0')}:{String(el % 60).padStart(2, '0')} / {p.minutes}:00</span></small>
              <button className="primary" disabled={busy || words < 20} onClick={send}>{busy ? 'Baholanmoqda…' : 'Topshirish va baho olish'}</button>
            </div>
          </>
        )}
      </div>
      {res && <AutoEstimate auto={res} kind={p?.exam || 'ielts'} />}
    </div>
  );
}

function RichTextBox({ text }) {
  return <div className="taskprompt">{text}</div>;
}

export function StudentWritings({ notify, user }) {
  const [list, reload] = useLoad(() => call('/writings'));
  const mySubj = SUBJECTS.find(([v]) => v === user?.study_subject)?.[0];
  const [f, setF] = useState({ subject: mySubj || SUBJECTS[0][0], title: '', body: '' });
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [last, setLast] = useState(null);
  const words = f.body.trim() ? f.body.trim().split(/\s+/).length : 0;
  const addFiles = (list) => {
    const ok = [...list].filter((x) => x.size <= 8 * 1024 * 1024);
    if (ok.length < list.length) notify('8 MB dan katta fayl qo‘shilmadi', true);
    setFiles((cur) => [...cur, ...ok].slice(0, 5));
  };
  const send = async (e) => {
    e.preventDefault();
    if (f.body.trim().length < 10 && !files.length) { notify('Javobni yozing yoki fayl / rasm yuklang', true); return; }
    setBusy(true);
    try {
      const payload = await Promise.all(files.map(async (x) => ({ filename: x.name, data: await readFile(x) })));
      const r = await post('/writings', { ...f, files: payload });
      setF({ ...f, title: '', body: '' }); setFiles([]); setLast(r.auto); notify(r.message); reload();
    } catch (er) { notify(er.message, true); }
    setBusy(false);
  };
  return (
    <>
      {mySubjects(user).includes('Ingliz tili') && <WritingPractice notify={notify} onSent={reload} />}
      <div className="panel">
        <h3>Yozma ish topshirish (istalgan fan)</h3>
        <p className="muted">Insho, esse yoki masala yechimini shu yerga yozing <b>yoki</b> fayl yuklang: Word (.docx), PDF, .txt yoki qo‘lda yozilgan ishning surati (JPG/PNG). Yozilgan matn darhol avtomatik baholanadi (taxminiy), so‘ng o‘qituvchi tekshirib yakuniy ball qo‘yadi.</p>
        <form onSubmit={send} className="form narrow">
          <div className="row2">
            <label>Fan<select value={f.subject} onChange={(e) => setF({ ...f, subject: e.target.value })}>{SUBJECTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label>Mavzu / topshiriq<input required value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="Masalan: Ona tili va jamiyat" /></label>
          </div>
          <label>Javob (ixtiyoriy, agar fayl yuklasangiz)<textarea rows={8} value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })} placeholder="Javobingizni shu yerga yozing…" /></label>
          <div className="dropzone small" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}>
            <Paperclip size={16} />
            <span>Faylni shu yerga tashlang yoki</span>
            <label className="ghost sm">tanlang<input type="file" multiple hidden accept=".docx,.pdf,.txt,image/png,image/jpeg,image/webp" onChange={(e) => { addFiles(e.target.files); e.target.value = ''; }} /></label>
            <small className="muted">Word, PDF, TXT yoki rasm · 5 tagacha · har biri 8 MB gacha</small>
          </div>
          {files.length > 0 && (
            <div className="filechips">{files.map((x, i) => <span key={i}>{x.name}<button type="button" onClick={() => setFiles(files.filter((_, j) => j !== i))}><X size={12} /></button></span>)}</div>
          )}
          <div className="formfoot"><small>{words} so‘z</small><button className="primary" disabled={busy}>{busy ? 'Yuborilmoqda…' : 'Yuborish va taxminiy baho olish'}</button></div>
        </form>
        {last && <AutoEstimate auto={last} />}
      </div>
      <div className="panel">
        <h3>Mening yozma ishlarim</h3>
        {list?.length ? list.map((w) => (
          <div className="writingrow" key={w.id}>
            <div>
              <b>{w.title}</b>
              <p>{w.subject} · {fmtDate(w.created_at)}{w.files?.length ? ` · ${w.files.length} ta rasm` : ''}</p>
              {w.status === 'checked' && <p className="gradedby"><Check size={13} /> {w.checked_by_name || 'O‘qituvchi'} {w.graded_from === 'auto' ? 'avtomatik taxminni tasdiqladi' : 'baho qo‘ydi'}</p>}
              <p>{w.status === 'checked' ? 'Izoh: ' + (w.feedback || 'izoh berilmagan')
                : w.auto ? `Taxminiy (avtomatik): ${w.kind === 'ielts' ? 'Band ' + String(w.auto.band).replace('.', ',') : w.auto.score + '/100'} · o‘qituvchi tekshiruvi kutilmoqda`
                  : 'O‘qituvchi tekshiruvi kutilmoqda'}</p>
              <WritingFiles files={w.file_urls || w.files} />
            </div>
            <div className="grade">{w.status === 'checked'
              ? (w.band != null ? `Band ${String(w.band).replace('.', ',')}` : `${w.score}/100`)
              : <Badge color="amber">{w.auto ? `~${w.auto.score}` : 'Kutilmoqda'}</Badge>}</div>
          </div>
        )) : <Empty>Hozircha yuborilgan ish yo‘q.</Empty>}
      </div>
    </>
  );
}

/* IELTS / Multilevel bo‘limlari alohida narxda; to‘liq test — tejamkor */
const so = (n) => Number(n).toLocaleString('ru-RU').replace(/,/g, ' ');
function SectionPrices({ sp }) {
  const rows = [['ielts', 'IELTS', 'Band 0–9 · Writing’ni o‘qituvchi tekshiradi'], ['cefr', 'Multilevel (ingliz tili)', '75 ballik shkala · B1, B2, C1'],
    ['daraja', 'Nemis, xitoy va koreys sertifikati', 'Daraja tanlanadi · Goethe, HSK, TOPIK']].filter(([k]) => sp[k]);
  return (
    <div className="panel">
      <h3>Til sertifikatlari: bo‘limlarni alohida topshiring</h3>
      <p className="muted">Faqat kerakli bo‘limni tanlang va faqat shuning uchun to‘lang. Hammasini birga olsangiz — arzonroq.</p>
      <div className="secprices">
        {rows.map(([k, title, sub]) => {
          const p = sp[k];
          const sum = p.listening + p.reading + p.writing;
          return (
            <div className="secprice" key={k}>
              <div className="sechead"><b>{title}</b><small>{sub}</small></div>
              {['listening', 'reading', 'writing'].map((x) => (
                <div className="secrow" key={x}><span>{PART_LABEL[x]}</span><b>{so(p[x])} so‘m</b></div>
              ))}
              <div className="secrow full"><span>To‘liq test <small>(3 bo‘lim)</small></span><b>{so(p.full)} so‘m</b></div>
              {sum > p.full && <div className="save">Tejaysiz: {so(sum - p.full)} so‘m</div>}
            </div>
          );
        })}
        <div className="secprice">
          <div className="sechead"><b>DTM va fan mocklari</b><small>Bir martalik</small></div>
          <div className="secrow"><span>DTM mock (90 savol)</span><b>{so(sp.dtm.full)} so‘m</b></div>
          <div className="secrow"><span>Fan sertifikati</span><b>{so(sp.subject.full)} so‘m</b></div>
          <div className="secrow"><span>SAT (98 savol)</span><b>{so(sp.sat.full)} so‘m</b></div>
          <div className="secrow full"><span>Amaliy testlar</span><b>Bepul</b></div>
        </div>
      </div>
    </div>
  );
}

export function PricingPage() {
  const [d] = useLoad(() => call('/public/overview'));
  return (
    <>
      <div className="plans">
        {(d?.plans || []).map((p) => (
          <div className={'plan ' + (p.highlight ? 'hot' : '')} key={p.id}>
            {p.highlight ? <span className="hotlabel">Eng ommabop</span> : null}
            <h3>{p.name}</h3>
            <div className="price">{Number(p.price).toLocaleString('ru-RU')}<small> so‘m {p.period && '/ ' + p.period}</small></div>
            <ul>{p.features.map((x) => <li key={x}><Check size={14} /> {x}</li>)}</ul>
          </div>
        ))}
      </div>
      {d?.section_prices && <SectionPrices sp={d.section_prices} />}
      <div className="info block"><div><h3>To‘lov qanday amalga oshiriladi?</h3>
        <ol>
          <li>«Hamyon» bo‘limida summani tanlang va ko‘rsatilgan kartaga Click, Payme, Uzum yoki bank ilovasi orqali o‘tkazing.</li>
          <li>To‘lov chekining rasmini yuklang. Administrator tekshirib tasdiqlaydi va pul hamyoningizga tushadi.</li>
          <li>Imtihonni boshlaganingizda narxi hamyondan avtomatik yechiladi. Yangi o‘quvchiga bitta bepul sinov beriladi.</li>
        </ol>
        <p>Naqd to‘lov qilsangiz, administrator summani hamyoningizga o‘zi qo‘shadi.</p></div></div>
    </>
  );
}


/* ───────────── Majburiy obuna: markaz va o‘qituvchi Telegram kanallari ───────────── */
export function SubscribeGate({ user, notify, onLogout }) {
  const [st, setSt] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [opened, setOpened] = useState({});
  const [botUrl, setBotUrl] = useState('');
  const load = (refresh) => call('/me/subscriptions' + (refresh ? '?refresh=true' : '')).then((r) => { setSt(r); setMsg(''); }).catch(() => {});
  useEffect(() => { load(false); }, [user.center_id, user.teacher_id, user.teacher2_id]); // eslint-disable-line react-hooks/exhaustive-deps
  // botni ulagandan so‘ng saytga qaytganda avtomatik yangilanadi
  useEffect(() => {
    const f = () => { if (document.visibilityState === 'visible' && st && !st.all_ok) load(false); };
    document.addEventListener('visibilitychange', f);
    window.addEventListener('focus', f);      // kompyuterdagi Telegram ilovasidan qaytganda sahifa «yashirin» bo‘lmagan bo‘ladi
    return () => { document.removeEventListener('visibilitychange', f); window.removeEventListener('focus', f); };
  }, [st]); // eslint-disable-line react-hooks/exhaustive-deps
  const bot = st?.mode === 'bot';
  // havola oldindan olinadi: so‘rovdan keyin ochilgan oynani iPhone to‘sib qo‘yadi
  const needLink = bot && !st.linked && !st.all_ok;
  useEffect(() => { if (needLink) post('/me/telegram/link', {}).then((r) => setBotUrl(r.url)).catch((e) => setMsg(e.message)); }, [needLink]);
  if (!st || st.all_ok) return null;

  const check = async () => {
    setBusy(true); setMsg('');
    try {
      const r = await post('/me/subscriptions/confirm', {});
      setSt(r);
      if (r.all_ok) notify(r.message); else setMsg(r.message);
    } catch (e) { setMsg(e.message); }
    setBusy(false);
  };
  const allOpened = st.channels.every((c) => opened[c.channel] || c.ok);
  return (
    <div className="modalbg">
      <div className="modal choicemodal subgate">
        <h3><Send size={18} /> {bot ? 'Telegram orqali tasdiqlash' : 'Majburiy obuna'}</h3>
        <p className="muted">Saytdan foydalanish uchun {bot && 'botga kiring va '}{st.channels.length > 1 ? `${st.channels.length} ta Telegram kanalning hammasiga` : 'Telegram kanalga'} obuna bo‘ling. Yangiliklar, mock sanalari va natijalar shu yerda e’lon qilinadi.</p>
        <div className="sublist">
          {bot && (
            <div className={'subrow' + (st.linked ? ' ok' : '')}>
              <div><small>{st.linked ? 'Botga ulandingiz' : 'Botni ochib, «Start»ni bosing'}</small><b>@{st.bot_username || 'dtm_pro_ai_bot'}</b></div>
              {st.linked ? <Badge color="green"><Check size={13} /> ulandi</Badge>
                : <a className="primary sm btnlink" href={botUrl || undefined} target="_blank" rel="noopener noreferrer">Botga kirish <ExternalLink size={13} /></a>}
            </div>
          )}
          {st.channels.map((c) => (
            <div className={'subrow' + (c.ok ? ' ok' : '')} key={c.channel}>
              <div>
                <small>{{ platform: 'Platforma kanali', center: 'O‘quv markazi kanali', teacher: 'O‘qituvchingiz kanali' }[c.kind]}{c.owner && ' · ' + c.owner}</small>
                <b>{c.channel}</b>
              </div>
              {c.ok ? <Badge color="green"><Check size={13} /> obuna</Badge> : (
                <a className="primary sm btnlink" href={c.link} target="_blank" rel="noopener noreferrer"
                  onClick={() => setOpened({ ...opened, [c.channel]: true })}>Obuna bo‘lish <ExternalLink size={13} /></a>
              )}
            </div>
          ))}
        </div>
        {msg && <p className="error" role="alert">{msg}</p>}
        <div className="modalbtns">
          <button className="ghost" onClick={onLogout}>Chiqish</button>
          {bot ? (
            <button className="primary" disabled={busy} onClick={check}><RefreshCw size={15} /> Tekshirish</button>
          ) : (
            <button className="primary" disabled={busy || !allOpened} title={allOpened ? '' : 'Avval kanallarni oching'} onClick={check}><Check size={15} /> Obuna bo‘ldim</button>
          )}
        </div>
      </div>
    </div>
  );
}
