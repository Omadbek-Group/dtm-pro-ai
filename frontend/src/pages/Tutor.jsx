import React, { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Check, Lock, Mic, ClipboardList, PenLine, Play, Volume2 } from 'lucide-react';
import { call, post, put } from '../api';
import { Empty } from '../ui';
import { useLoad, TopicChips } from './Student';
import { BoardLesson, Owl } from './Board';
import { LiveTalk, SpeakingExam } from './Speaking';
import { WriteWork } from './Mashq';
import { Talaffuz } from './Talaffuz';
import { speak } from '../ovoz';

const TOPIC = 't'; // AI tayyorlagan mavzu darsi (backend: /api/lessons/t/<id>)
const LANGS = ['en', 'de', 'zh', 'ru', 'ko', 'ar', 'tr'];
const isLang = (subject) => subject.endsWith(' tili') && subject !== 'Ona tili';
// Gapir’dagi (personas.js) o‘quvchilarga ochiq ustozlar
const LEVEL_KEY = 'dtm_til_daraja';
const TEACHERS = [
  ['talabchan', '🧐', 'Talabchan', 'Qoidasi bilan tuzatadi'], ['hazilkash', '😜', 'Hazilkash', 'Kuldirib o‘rgatadi'],
  ['qattiqqol', '😠', 'Qattiqqo‘l', 'Xatoni kechirmaydi'], ['shijoatli', '🤩', 'Shijoatli', 'Ruhingizni ko‘taradi'],
  ['tezkor', '⚡', 'Tezkor', 'Savol ketidan savol'], ['erinchoq', '🥱', 'Erinchoq', 'O‘zingizga tushuntirtiradi'],
  ['motivator', '🦁', 'Motivator', 'Maqsadingizga yetaklaydi'],
];

/* Uy vazifasi: so‘z kartochkalari, keyin test */
function Homework({ code, n, lesson, pass, hasNext, forDtm, onExit, onNext, onReplay, onTest, onTalk }) {
  const [card, setCard] = useState(0);
  const [open, setOpen] = useState(false);
  const [answers, setAnswers] = useState([]);
  const [result, setResult] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const { words, quiz } = lesson;
  const q = answers.length;

  const finish = async (all) => {
    setBusy(true);
    setErr('');
    try { setResult(await post(`/lessons/${code}/${n}/finish`, { answers: all })); window.scrollTo(0, 0); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  const pick = (k) => {
    const all = [...answers, k];
    setAnswers(all);
    if (all.length === quiz.length) finish(all);
  };

  const head = <button className="ghost" onClick={onExit}><ArrowLeft size={15} /> AI ustoz</button>;
  if (result) {
    return (
      <>
        {head}
        <div className="panel hwresult">
          <Owl size={84} />
          <h3>{result.passed ? 'Zo‘r! Dars o‘zlashtirildi' : 'Yana bir oz qoldi'}</h3>
          <b>{result.percent}%</b>
          <p className="muted">{result.passed ? (hasNext ? 'Keyingi dars ochildi.' : forDtm ? 'Endi bilimingizni DTM testda sinab ko‘ring.' : 'Endi shu mavzuda ustoz bilan gaplashib ko‘ring yoki yangi mavzu tanlang.') : `Dars ${pass}% dan o‘zlashtirilgan hisoblanadi. Uni qayta ko‘ring yoki testni yana yeching.`}</p>
          <div className="hwbtns">
            {result.passed && hasNext && <button className="primary" onClick={onNext}>Keyingi dars <ArrowRight size={15} /></button>}
            {result.passed && !hasNext && forDtm && <button className="primary" onClick={onTest}><ClipboardList size={15} /> DTM test</button>}
            <button className="ghost" onClick={() => { setAnswers([]); setResult(null); }}>Testni qayta yechish</button>
            <button className="ghost" onClick={onReplay}>Darsni qayta ko‘rish</button>
            <button className="ghost" onClick={onTalk}><Mic size={15} /> Ustoz bilan gaplashish</button>
          </div>
        </div>
        <div className="panel">
          <h3>Yozma vazifa</h3>
          <WriteWork url={`/lessons/${code}/${n}/work`} label={isLang(lesson.subject) ? 'Yangi so‘zlar bilan shu tilda 3–5 gap yozing' : 'Mavzuni o‘z so‘zingiz bilan tushuntiring va bitta misol keltiring'}
            placeholder="Shu yerga yozing. AI ustoz o‘qib, xatosini tushuntiradi." />
        </div>
        <div className="panel">
          <h3>Javoblar</h3>
          {quiz.map((x, k) => {
            const r = result.items[k];
            return (
              <div className="spkfix" key={x.q}><span>{x.q}</span>{!r.ok && <s>{x.options[answers[k]]}</s>}<b>{x.options[r.correct]}</b><small className="muted">{r.why}</small></div>
            );
          })}
        </div>
      </>
    );
  }
  if (card < words.length) {
    const w = words[card];
    return (
      <>
        {head}
        <div className="hw">
          <small className="muted">Yodda saqlang · {card + 1} / {words.length}</small>
          <button className={'flash' + (open ? ' open' : '')} onClick={() => setOpen(!open)} aria-expanded={open}>
            <b className={w.word.length > 14 ? 'long' : ''} lang={LANGS.includes(code) ? code : undefined}>{w.word}</b>{w.read && <span>{w.read}</span>}
            {open ? <em>{w.uz}</em> : <small className="muted">Ma’nosini eslang, keyin bosing</small>}
          </button>
          <div className="hwbtns">
            <button className="ghost" onClick={() => setCard(words.length)}>Testga o‘tish</button>
            <button className="primary" onClick={() => { setOpen(false); setCard(card + 1); }}>{card + 1 < words.length ? 'Keyingi so‘z' : 'Testni boshlash'} <ArrowRight size={15} /></button>
          </div>
        </div>
      </>
    );
  }
  return (
    <>
      {head}
      <div className="hw">
        {q < quiz.length ? (
          <>
            <small className="muted">Test · {q + 1} / {quiz.length}</small>
            <div className="panel hwq"><h3>{quiz[q].q}</h3>
              {quiz[q].options.map((o, k) => <button className="hwopt" key={`${q}-${o}`} onClick={() => pick(k)}>{o}</button>)}
            </div>
          </>
        ) : <Empty>{busy ? 'Tekshirilyapti…' : <><p className="error">{err}</p><button className="primary" onClick={() => finish(answers)}>Qayta yuborish</button></>}</Empty>}
      </div>
    </>
  );
}

/* Tayyor darslar: hozirgi dars katta kartochkada, qolganlari yo‘l bo‘lib turadi */
function Course({ title = 'Darslar yo‘li', lessons, pass, next, onOpen, onTalk }) {
  const done = lessons.filter((l) => (l.percent ?? 0) >= pass).length;
  return (
    <section>
      <h3 className="secthead">{title} <small>{done} / {lessons.length}</small></h3>
      {next && (
        <div className="lnow">
          <small>{next.n}-dars, hozirgi</small>
          <b>{next.title}</b>
          <p>{next.goal}</p>
          <div>
            <button className="primary" onClick={() => onOpen(next.n)}><Play size={17} /> {next.percent == null ? 'Boshlash' : 'Davom etish'}</button>
            <button className="ghost" onClick={() => onTalk(next.n)}><Mic size={17} /> Gaplashish</button>
          </div>
        </div>
      )}
      <ol className="lpath">
        {lessons.filter((l) => l !== next).map((l, i) => {
          const ok = (l.percent ?? 0) >= pass;
          return (
            <li key={l.n} className={ok ? 'ok' : l.open ? '' : 'shut'}>
              <button disabled={!l.open} onClick={() => onOpen(l.n)}>
                <i>{ok ? <Check size={17} /> : l.purpose ? i + 1 : l.n}</i>
                <b>{l.title}</b>
                {l.percent != null ? <em>{l.percent}%</em> : !l.open && <Lock size={16} aria-label="Oldingi dars topshirilgach ochiladi" />}
              </button>
              {l.open && <button className="lmic" onClick={() => onTalk(l.n)} aria-label={`${l.title}: ustoz bilan gaplashish`}><Mic size={18} /></button>}
            </li>
          );
        })}
      </ol>
    </section>
  );
}

/* Til va ona tili darslarida so‘z va harflar asl yozilishida qoladi */
export function TutorPage({ subject, ...props }) {
  return <div translate={subject.endsWith(' tili') ? 'no' : undefined}><Tutor {...props} /></div>;
}

function Tutor({ user, setUser, notify, nav, start, onStarted }) {
  const [data, reload, loadErr] = useLoad(() => call('/lessons'));
  const [view, setView] = useState('home'); // home | board | homework | talk | exam | talaffuz
  const [cur, setCur] = useState(null); // { code, n, lesson }
  const [about, setAbout] = useState(null); // qaysi dars haqida gaplashiladi: { code, n } yoki null (butun fan)
  // til darajasi: A1…C2, bo‘sh — DTM. Avval telefonda saqlanardi, endi akkauntda
  const [picked, setPicked] = useState(() => (user.lang_goal === 'dtm' ? '' : user.lang_level || (localStorage.getItem(LEVEL_KEY) ?? { 1: 'A1', 2: 'B1', 3: 'B2' }[user.study_level] ?? (user.lang_goal ? 'A1' : ''))));
  const [who, setWho] = useState(''); // tanlangan ovozli ustoz
  const [topic, setTopic] = useState('');
  const [making, setMaking] = useState(''); // ustoz tayyorlayotgan mavzu
  const [busy, setBusy] = useState(false);
  const live = useRef(true);

  const show = (v) => { setView(v); window.scrollTo(0, 0); };
  const open = async (code, n) => {
    setBusy(true);
    try {
      const lesson = await call(`/lessons/${code}/${n}`);
      if (live.current) { setCur({ code, n, lesson }); show('board'); }
    } catch (e) { notify(e.message, true); }
    setBusy(false);
  };
  const learn = async (t) => {
    setMaking(t.topic);
    window.scrollTo(0, 0);
    try { await open(TOPIC, (await post('/lessons/topic', { subject: t.subject, topic: t.topic, level: t.level || '' })).id); } catch (e) { notify(e.message, true); }
    setMaking('');
  };
  useEffect(() => {
    live.current = true;
    if (start) { onStarted(); if (start.talk) show('talk'); else learn(start); }
    return () => { live.current = false; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (loadErr) return <p className="error">{loadErr}</p>;
  if (!data) return <p className="muted">Yuklanmoqda…</p>;
  if (!data.enabled) return <Empty>AI ustoz tez orada ishga tushadi. Hozircha DTM testlarni yeching.</Empty>;

  const { subject, code, lessons, pass_percent: pass } = data;
  const level = data.levels.find((l) => l.id === picked);
  const purpose = data.purposes.find((p) => p.id === (level ? user.lang_goal : 'dtm'));
  const pick = async (id, goal) => {
    setPicked(id);
    try { setUser(await put('/me/lang', { goal, level: id })); localStorage.removeItem(LEVEL_KEY); } catch (e) { notify(e.message, true); }
  };
  const base = lessons.filter((l) => !l.purpose);
  const own = level ? lessons.filter((l) => l.purpose && l.purpose === purpose?.id) : [];      // tanlangan maqsadga tayyor darslar
  const next = base.find((l) => l.open && (l.percent ?? 0) < pass);
  const leave = () => { reload(); show('home'); };
  const talk = (lesson, teacher = '') => { setAbout(lesson); setWho(teacher); show('talk'); };
  const back = <button className="ghost" onClick={() => show('home')}><ArrowLeft size={15} /> AI ustoz</button>;

  if (making) {
    return (
      <div className="panel hwresult" role="status">
        <Owl size={96} />
        <h3>«{making}» darsini tayyorlayapman</h3>
        <p className="muted">Yangi mavzu bir daqiqagacha vaqt oladi. Keyingi safar darrov ochiladi.</p>
      </div>
    );
  }
  if (view === 'board') {
    return <BoardLesson key={`${cur.code}-${cur.n}`} code={cur.code} n={cur.n} byAi={cur.code === TOPIC} lesson={cur.lesson} onExit={leave} onHomework={() => show('homework')} onTalk={() => talk(cur)}
      label={cur.lesson.subject + (cur.code === TOPIC ? '' : lessons[cur.n - 1].purpose ? ` · ${lessons[cur.n - 1].unit}` : ` · ${cur.n}-dars`)} />;
  }
  if (view === 'homework') {
    return <Homework key={`${cur.code}-${cur.n}`} code={cur.code} n={cur.n} lesson={cur.lesson} pass={pass} hasNext={cur.code !== TOPIC && cur.n < lessons.length && lessons[cur.n].purpose === lessons[cur.n - 1].purpose}
      forDtm={cur.code === TOPIC ? !level : !lessons[cur.n - 1].purpose} onExit={leave} onNext={() => { reload(); open(cur.code, cur.n + 1); }} onReplay={() => show('board')} onTest={() => nav('exams')} onTalk={() => talk(cur)} />;
  }
  if (view === 'talk') return <>{back}<LiveTalk lesson={about} teacher={who} level={about && about.code !== TOPIC && data.talk ? lessons[about.n - 1].level : level?.id} /></>;
  if (view === 'talaffuz') return <>{back}<Talaffuz code={code} onTalk={() => talk(null)} /></>;
  if (view === 'exam') return <>{back}<SpeakingExam notify={notify} lang={code} /></>;

  const weak = level ? [] : data.weak.map((t) => ({ ...t, subject }));
  const goalTopics = ((level && purpose?.topics[level.id]) || []).map((t) => ({ subject, topic: t, level: level.id }));
  const rest = level ? level.topics.map((t) => ({ subject, topic: t, level: level.id }))
    : data.topics.filter((t) => !weak.some((x) => x.topic === t)).map((t) => ({ subject, topic: t }));
  return (
    <div className="tutor">
      <section className="thero">
        <Owl size={132} />
        <h2>Nimani tushuntiray?</h2>
        <p>Mavzuni yozing. Doskada ko‘rsatib, ovoz bilan tushuntiraman. Tushunmasangiz, to‘xtatib so‘rang.</p>
        {data.levels.length > 0 && (
          <>
            <div>
              <b className="tlabel">Nima uchun o‘rganasiz?</b>
              <div className="lvls" role="group" aria-label="Nima uchun o‘rganasiz?">
                {data.purposes.map((p) => <button key={p.id} aria-pressed={p === purpose} onClick={() => pick(p.id === 'dtm' ? '' : level?.id || user.lang_level || 'A1', p.id)}>{p.name}</button>)}
              </div>
            </div>
            {level && <div>
              <b className="tlabel">Darajangiz</b>
              <div className="lvls" role="group" aria-label="Darajangiz">
                {data.levels.map((l) => <button key={l.id} aria-pressed={l === level} onClick={() => pick(l.id, purpose?.id || 'muloqot')}>{l.name}</button>)}
              </div>
            </div>}
          </>
        )}
        <form className="topicask" onSubmit={(e) => { e.preventDefault(); learn({ subject, topic: topic.trim(), level: level?.id }); }}>
          <input value={topic} onChange={(e) => setTopic(e.target.value)} minLength={3} maxLength={120} required aria-label="Mavzu"
            placeholder={rest.length ? `Masalan: ${(goalTopics[0] || rest[0]).topic}` : 'Qaysi mavzuni o‘rganamiz?'} />
          <button disabled={busy} aria-label="Tushuntir"><ArrowRight size={22} /></button>
        </form>
        {weak.length > 0 && <div><b className="tlabel">Testda xato qilganlaringiz</b><TopicChips topics={weak} disabled={busy} onPick={learn} /></div>}
        {goalTopics.length > 0 && <div><b className="tlabel">{purpose.name} uchun mavzular, {level.name}</b><TopicChips topics={goalTopics} disabled={busy} onPick={learn} /></div>}
        {rest.length > 0 && <div><b className="tlabel">{level ? level.name : code === 'das' ? 'Dasturlash' : 'DTM'} mavzulari</b><TopicChips topics={rest} disabled={busy} onPick={learn} /></div>}
      </section>

      {own.length > 0 && <Course title={`${purpose.name} uchun tayyor darslar`} lessons={own} pass={pass} onOpen={(n) => !busy && open(code, n)} onTalk={(n) => talk({ code, n })} />}

      {subject === 'Matematika' && (
        <button className="spkexam mashqlink" onClick={() => nav('mashq')}><PenLine size={20} /><b>Yozma mashq</b><small>Tenglama, geometriya va masala. Yechimingizni ustoz tekshiradi</small></button>
      )}

      <section>
        <h3 className="secthead">Kim bilan gaplashasiz?</h3>
        <p className="tnote">Mikrofonda jonli suhbat, mavzu: {subject}{level ? `, ${level.name} darajada` : ''}.{data.talk && ' Talaffuzingizni ham tuzatadi.'}</p>
        <div className="coaches">
          {TEACHERS.map(([id, face, who, how]) => (
            <button key={id} className={'coach c-' + id} onClick={() => talk(null, id)}>
              <span aria-hidden="true">{face}</span><b>{who}</b><small>{how}</small><i><Mic size={18} /></i>
            </button>
          ))}
        </div>
        {LANGS.includes(code) && <button className="spkexam" onClick={() => show('talaffuz')}><Volume2 size={20} /><b>Talaffuz mashqi</b><small>Tinglang, takrorlang, qaysi so‘z tushunarsiz chiqqanini ko‘ring</small></button>}
        {data.exam && <button className="spkexam" onClick={() => (code === 'en' ? show('exam') : nav('exams'))}><Mic size={20} /><b>{code === 'en' ? 'Speaking imtihoni' : 'Sertifikat imtihoni: gapirish'}</b><small>{code === 'en' ? '12 daqiqa, AI baholaydi' : 'AI baholaydi'}</small><ArrowRight size={20} /></button>}
      </section>

      {base.length > 0 && (!level || level.id === 'A1') && <Course lessons={base} pass={pass} next={next} onOpen={(n) => !busy && open(code, n)} onTalk={(n) => talk({ code, n })} />}
    </div>
  );
}
