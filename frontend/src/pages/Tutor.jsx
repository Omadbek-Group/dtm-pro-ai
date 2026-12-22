import React, { useState } from 'react';
import { ArrowLeft, ArrowRight, Check, Lock, Mic, MessagesSquare, PenLine, BookOpen, Play } from 'lucide-react';
import { call, post } from '../api';
import { Empty } from '../ui';
import { useLoad } from './Student';
import { BoardLesson, Owl } from './Board';
import { LiveTalk, SpeakingExam } from './Speaking';

const LANG_KEY = 'dtm_tutor_lang';

/* Uy vazifasi: so‘z kartochkalari, keyin test */
function Homework({ lang, n, lesson, pass, hasNext, onExit, onNext, onReplay }) {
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
    try { setResult(await post(`/lessons/${lang}/${n}/finish`, { answers: all })); window.scrollTo(0, 0); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  const pick = (k) => {
    const all = [...answers, k];
    setAnswers(all);
    if (all.length === quiz.length) finish(all);
  };

  const head = <button className="ghost" onClick={onExit}><ArrowLeft size={15} /> Darslar</button>;
  if (result) {
    return (
      <>
        {head}
        <div className="panel hwresult">
          <Owl size={84} />
          <h3>{result.passed ? 'Zo‘r! Dars o‘zlashtirildi' : 'Yana bir oz qoldi'}</h3>
          <b>{result.percent}%</b>
          <p className="muted">{result.passed ? (hasNext ? 'Keyingi dars ochildi.' : 'Bu bosqichdagi hamma darslarni tugatdingiz.') : `Keyingi dars ${pass}% dan ochiladi. Darsni qayta ko‘ring yoki testni yana yeching.`}</p>
          <div className="hwbtns">
            {result.passed && hasNext && <button className="primary" onClick={onNext}>Keyingi dars <ArrowRight size={15} /></button>}
            <button className="ghost" onClick={() => { setAnswers([]); setResult(null); }}>Testni qayta yechish</button>
            <button className="ghost" onClick={onReplay}>Darsni qayta ko‘rish</button>
          </div>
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
          <small className="muted">Yangi so‘zlar · {card + 1} / {words.length}</small>
          <button className={'flash' + (open ? ' open' : '')} onClick={() => setOpen(!open)} aria-expanded={open}>
            <b lang={lang}>{w.word}</b><span>{w.read}</span>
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

function Course({ course, pass, onOpen, onBack }) {
  const units = [...new Set(course.lessons.map((l) => l.unit))];
  const next = course.lessons.find((l) => l.open && (l.percent ?? 0) < pass);
  return (
    <>
      <button className="ghost" onClick={onBack}><ArrowLeft size={15} /> AI ustoz</button>
      {units.map((u, k) => (
        <section className="unit" key={u}>
          <h3><span>{k + 1}-bo‘lim</span> {u}</h3>
          {course.lessons.filter((l) => l.unit === u).map((l) => {
            const ok = (l.percent ?? 0) >= pass;
            return (
              <button className={'lrow' + (ok ? ' ok' : '') + (l === next ? ' now' : '')} key={l.n} disabled={!l.open} onClick={() => onOpen(l.n)}>
                <i>{ok ? <Check size={17} /> : l.open ? l.n : <Lock size={15} />}</i>
                <span><b>{l.title}</b><small>{l.open ? l.goal : 'Oldingi dars topshirilgach ochiladi'}</small></span>
                {l.percent != null && <em>{l.percent}%</em>}
                {l === next && <Play size={18} />}
              </button>
            );
          })}
        </section>
      ))}
    </>
  );
}

export function TutorPage({ notify, nav }) {
  const [data, reload, loadErr] = useLoad(() => call('/lessons'));
  const [lang, setLangState] = useState(() => localStorage.getItem(LANG_KEY) || 'en');
  const [view, setView] = useState('home'); // home | course | board | homework | talk | exam
  const [cur, setCur] = useState(null); // { n, lesson }
  const [busy, setBusy] = useState(false);

  if (loadErr) return <p className="error">{loadErr}</p>;
  if (!data) return <p className="muted">Yuklanmoqda…</p>;
  if (!data.enabled) return <Empty>AI ustoz hali yoqilmagan. Administrator serverda GAPIR_SECRET ni o‘rnatishi kerak.</Empty>;

  const course = data.langs.find((l) => l.id === lang) || data.langs[0];
  const pass = data.pass_percent;
  const done = course.lessons.filter((l) => (l.percent ?? 0) >= pass).length;
  const next = course.lessons.find((l) => l.open && (l.percent ?? 0) < pass);
  const setLang = (id) => { localStorage.setItem(LANG_KEY, id); setLangState(id); };
  const show = (v) => { setView(v); window.scrollTo(0, 0); };
  const open = async (n) => {
    setBusy(true);
    try { setCur({ n, lesson: await call(`/lessons/${course.id}/${n}`) }); show('board'); } catch (e) { notify(e.message, true); }
    setBusy(false);
  };
  const toCourse = () => { reload(); show('course'); };
  const back = <button className="ghost" onClick={() => show('home')}><ArrowLeft size={15} /> AI ustoz</button>;

  if (view === 'board') return <BoardLesson key={`${course.id}-${cur.n}`} lang={course.id} n={cur.n} count={course.lessons.length} lesson={cur.lesson} onExit={toCourse} onHomework={() => show('homework')} />;
  if (view === 'homework') {
    return <Homework lang={course.id} n={cur.n} lesson={cur.lesson} pass={pass} hasNext={cur.n < course.lessons.length}
      onExit={toCourse} onNext={() => { reload(); open(cur.n + 1); }} onReplay={() => show('board')} />;
  }
  if (view === 'course') return <Course course={course} pass={pass} onOpen={open} onBack={() => show('home')} />;
  if (view === 'talk') return <>{back}<LiveTalk /></>;
  if (view === 'exam') return <>{back}<SpeakingExam notify={notify} /></>;

  return (
    <div className="tutor">
      <section className="tcard tlearn">
        <div className="ttop"><Owl size={76} /><div><h3>O‘rganish</h3><p>Ustoz doskaga yozib, ovoz bilan tushuntiradi. Tushunmasangiz, to‘xtatib so‘rang.</p></div></div>
        <div className="seg wrap">
          {data.langs.map((l) => <button key={l.id} className={l.id === course.id ? 'on' : ''} aria-pressed={l.id === course.id} onClick={() => setLang(l.id)}>{l.name}</button>)}
        </div>
        <button className="primary big" disabled={busy} onClick={() => (next ? open(next.n) : show('course'))}>
          <Play size={18} /> {next ? `${next.n}-dars: ${next.title}` : 'Hamma darslar tugadi'}
        </button>
        <div className="tprog"><div className="bar"><i style={{ width: `${(done / course.lessons.length) * 100}%` }} /></div>
          <button className="link" onClick={() => show('course')}>{done} / {course.lessons.length} dars · hammasini ko‘rish</button></div>
      </section>

      <section className="tcard ttalk">
        <div className="faces" aria-hidden="true"><span>😠</span><span>🧑‍🏫</span><span>😄</span><span>🤗</span></div>
        <h3>Gaplashish</h3>
        <p>Personajni tanlang va mikrofonda jonli gaplashing. Xatolaringizni darrov to‘g‘rilaydi.</p>
        <button className="big" onClick={() => show('talk')}><MessagesSquare size={18} /> Personajni tanlash</button>
      </section>

      <section className="tcard tmock">
        <h3>Mock</h3>
        <p>Haqiqiy imtihon formatidagi testlar</p>
        <button className="m1" onClick={() => show('exam')}><Mic size={18} /> Speaking <small>4 qism · 12 daqiqa</small></button>
        <button className="m2" onClick={() => nav('writing')}><PenLine size={18} /> Writing <small>mashq va baho</small></button>
        <button className="m3" onClick={() => nav('exams')}><BookOpen size={18} /> Reading va Listening <small>Multilevel, IELTS</small></button>
      </section>
    </div>
  );
}
