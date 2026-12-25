import React, { useEffect, useRef, useState } from 'react';
import { Mic, SkipForward, X, Volume2, Hourglass } from 'lucide-react';
import { API, call, post } from '../api';
import { Badge, Empty, fmtDate, levelTone, ml75, RichText } from '../ui';
import { num, readFile } from './English';
import { Fixes } from './Daraja';
import { useLoad } from './Student';

const SPEECH_LANG = { en: 'en-GB', de: 'de-DE', zh: 'zh-CN' };
const PART_NAME = { 1.1: 'Shaxsiy savollar', 1.2: 'Rasmlarni taqqoslash', 2: 'Mavzu bo‘yicha nutq', 3: 'Ikki tomonlama fikr' };
const partName = (exam, t) => (exam.exam ? t.title : `Part ${t.part}`);
const total = (item) => (item.exam ? `${num(item.result.parts.reduce((s, p) => s + p.score, 0))} / ${item.result.parts.reduce((s, p) => s + p.max, 0)}` : `${ml75(item.percent)} / 75`);
const VOICE_WAIT = 12000; // AI ovozi shuncha kutiladi, keyin brauzer ovozi
const BUSY_WAIT = 8000; // AI band bo‘lsa (503) shuncha kutib, qayta yuboriladi
const BUSY_TRIES = 15;
const clock = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
const wait = (ms) => new Promise((r) => { setTimeout(r, ms); });
const readTime = (text) => 2500 + text.length * 90;

/* AI ovozi chiqmasa: brauzer ovozi; u ham bo‘lmasa (ba’zi Telegram oynalarida) — o‘qish uchun vaqt */
function browserSay(text, lang) {
  const synth = window.speechSynthesis;
  if (!synth) return wait(readTime(text));
  return Promise.race([wait(readTime(text) * 2), new Promise((done) => {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = SPEECH_LANG[lang];
    u.onend = done;
    u.onerror = () => wait(readTime(text)).then(done);
    synth.speak(u);
  })]);
}

function chime(ctx) {
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.frequency.value = 880;
  gain.gain.setValueAtTime(0.25, ctx.currentTime);
  gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.5);
  osc.connect(gain).connect(ctx.destination);
  osc.start();
  osc.stop(ctx.currentTime + 0.5);
}

function TaskView({ task }) {
  return (
    <>
      {task.card && <RichText as="div" className="taskprompt" text={task.card} />}
      {task.pictures && (
        <div className="spkpics">
          {task.pictures.map((p) => <figure key={p.about}><span aria-hidden="true">{p.emoji}</span><figcaption>{p.about}</figcaption></figure>)}
        </div>
      )}
      {!task.hide && task.say.split('\n').map((q) => <p className="spkq" key={q}>{q}</p>)}
      {task.for && (
        <div className="spkargs">
          <div><b>FOR</b><ul>{task.for.map((x) => <li key={x}>{x}</li>)}</ul></div>
          <div><b>AGAINST</b><ul>{task.against.map((x) => <li key={x}>{x}</li>)}</ul></div>
        </div>
      )}
    </>
  );
}

function Runner({ exam, media, onDone, onExit }) {
  const [i, setI] = useState(0);
  const [phase, setPhase] = useState('ask'); // ask | prep | record | send | error
  const [left, setLeft] = useState(0);
  const [err, setErr] = useState('');
  const live = useRef(true);
  const skip = useRef(null);
  const audio = useRef(null);
  const answers = useRef([]);
  const box = useRef(null);
  const { stream, ctx } = media;
  const task = exam.tasks[i];

  const countdown = (secs) => new Promise((done) => {
    const end = Date.now() + secs * 1000;
    const finish = () => { clearInterval(t); skip.current = null; done(); };
    const t = setInterval(() => {
      const s = Math.max(0, Math.ceil((end - Date.now()) / 1000));
      setLeft(s);
      if (!s) finish();
    }, 200);
    setLeft(secs);
    skip.current = finish;
  });

  const say = async (voice, text) => {
    try {
      const { name } = await Promise.race([voice, wait(VOICE_WAIT).then(() => { throw new Error('kech'); })]);
      if (!live.current) return;
      const a = new Audio(`${API}/media/${name}`);
      audio.current = a;
      // qo‘ng‘iroq yoki uzilgan yuklash audioni to‘xtatib qo‘ysa ham imtihon davom etadi
      await Promise.race([wait(15000 + readTime(text)), new Promise((ok, no) => { a.onended = ok; a.onerror = no; a.play().catch(no); })]);
      a.pause();
    } catch {
      if (live.current) await browserSay(text, exam.lang);
    }
  };

  const record = async (secs) => {
    const rec = new MediaRecorder(stream, { audioBitsPerSecond: 32000 });
    const chunks = [];
    const stopped = new Promise((r) => { rec.onstop = r; });
    rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    rec.start();
    await countdown(secs);
    if (rec.state !== 'inactive') rec.stop();
    await stopped;
    const type = (rec.mimeType || chunks[0]?.type || 'audio/webm').split(';')[0];
    return chunks.length ? { mime: type, data: await readFile(new Blob(chunks, { type })) } : { mime: '', data: '' };
  };

  const send = async (tries = BUSY_TRIES) => {
    setPhase('send');
    try {
      const r = await post(`/speaking/${exam.id}/submit`, { answers: answers.current });
      if (live.current) onDone(r);
    } catch (e) {
      if (e.status === 503 && tries > 0) {
        await wait(BUSY_WAIT);
        if (live.current) await send(tries - 1);
        return;
      }
      setErr(e.message);
      setPhase('error');
    }
  };

  // mikrofon o‘rtada uzilsa: yozilgan javoblar yo‘qolmaydi, qolganlari bo‘sh yuboriladi
  const broken = (e) => {
    if (!live.current) return;
    const some = answers.current.some((a) => a.data);
    while (some && answers.current.length < exam.tasks.length) answers.current.push({ mime: '', data: '' });
    setErr(`Yozib olishda xato: ${e.message}${some ? '. Shu paytgacha yozilgan javoblarni baholatishingiz mumkin.' : ''}`);
    setPhase(some ? 'error' : 'broken');
  };

  const run = async () => {
    // savollar ovozi oldindan, ketma-ket tayyorlanadi
    let prev = Promise.resolve();
    const voices = exam.tasks.map((_, n) => {
      const v = prev.then(() => (live.current ? call(`/speaking/${exam.id}/voice/${n}`) : Promise.reject(new Error('yopildi'))));
      prev = v.catch(() => {});
      return v;
    });
    voices.forEach((v) => v.catch(() => {}));
    for (const [n, t] of exam.tasks.entries()) {
      setI(n);
      setPhase('ask');
      await say(voices[n], t.say);
      if (!live.current) return;
      if (t.prep) { setPhase('prep'); await countdown(t.prep); }
      if (!live.current) return;
      chime(ctx);
      await wait(500);
      if (!live.current) return;
      setPhase('record');
      answers.current.push(await record(t.secs));
      if (!live.current) return;
    }
    stream.getTracks().forEach((x) => x.stop());
    await send();
  };

  useEffect(() => {
    const warn = (e) => e.preventDefault();
    window.addEventListener('beforeunload', warn);
    box.current.showModal();
    run().catch(broken);
    return () => {
      live.current = false;
      window.removeEventListener('beforeunload', warn);
      audio.current?.pause();
      window.speechSynthesis?.cancel();
      skip.current?.();
      stream.getTracks().forEach((x) => x.stop());
      ctx.close();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const exit = () => { if (window.confirm('Imtihondan chiqilsinmi? Javoblaringiz saqlanmaydi.')) onExit(); };
  const status = {
    ask: <><Volume2 size={18} /> Savolni tinglang</>,
    prep: <><Hourglass size={18} /> Tayyorlaning</>,
    record: <><Mic size={18} /> Gapiring, yozilyapti</>,
  }[phase];

  return (
    <dialog className="spk sk-speaking" ref={box} aria-label="Speaking imtihoni" onCancel={(e) => { e.preventDefault(); exit(); }}>
      <div className="spkhead">
        <div><b>{partName(exam, task)}</b><small className="muted">{exam.exam ? exam.title : PART_NAME[task.part]} · {i + 1} / {exam.tasks.length}</small></div>
        {(phase === 'prep' || phase === 'record') && <div className={'timer' + (left <= 5 ? ' danger' : '')} role="timer">{clock(left)}</div>}
        <button className="iconbtn" onClick={exit} aria-label="Imtihondan chiqish"><X size={18} /></button>
      </div>
      <div className="panel spkbody">
        {status ? (
          <>
            <TaskView task={task} />
            <div className={'spkstate ' + phase} aria-live="polite">{status}</div>
            {phase !== 'ask' && (
              <button className="ghost" onClick={() => skip.current?.()}><SkipForward size={15} /> {phase === 'prep' ? 'Tayyorman' : 'Javobni tugatdim'}</button>
            )}
          </>
        ) : phase === 'send' ? (
          <Empty>AI javoblaringizni tinglab, baholayapti. Bir daqiqagacha vaqt olishi mumkin, oynani yopmang.</Empty>
        ) : (
          <>
            <p className="error">{err}</p>
            {phase === 'error' && <><p className="muted">Javoblaringiz shu oynada turibdi, qayta yozish shart emas.</p><button className="primary" onClick={() => send()}>Yuborish</button></>}
          </>
        )}
      </div>
    </dialog>
  );
}

export function SpeakingResult({ item, langs, onBack }) {
  const r = item.result;
  return (
    <>
      {onBack && <button className="ghost" onClick={onBack}>← Orqaga</button>}
      <div className="bands spkbands">
        <div className="bandcard total"><small>Umumiy ball (taxminiy)</small><b>{total(item)}</b><span className="small">{item.level} · {item.title || langs[item.lang]}</span></div>
        {r.parts.map((p) => (
          <div className="bandcard" key={p.part}><small>{item.exam ? (item.tasks.find((t) => t.part === p.part)?.title || 'Talaffuz') : `Part ${p.part}`}</small><b>{num(p.score)}</b><span className="muted small">{p.max} dan</span><p className="small">{p.comment}</p></div>
        ))}
      </div>
      {r.mistakes.length > 0 && (
        <div className="panel"><h3>Xatolar ustida ishlash</h3>
          <Fixes mistakes={r.mistakes} />
        </div>
      )}
      {r.tips.length > 0 && <div className="panel"><h3>Maslahatlar</h3><ul className="tips">{r.tips.map((t) => <li key={t}>{t}</li>)}</ul></div>}
      <div className="panel"><h3>Javoblaringiz matni</h3>
        {item.tasks.map((t, n) => <div className="spkfix" key={t.part + t.say}><small className="muted">{partName(item, t)} · {t.say}</small><span>{r.answers[n] || 'Javob eshitilmadi'}</span></div>)}
      </div>
      <p className="muted small">Bahoni AI qo‘ydi. Bu mashq uchun taxminiy ball, rasmiy natija emas.</p>
    </>
  );
}

/* lesson: { code, n } — shu dars bo‘yicha; bo‘lmasa tanlangan fan bo‘yicha */
export function LiveTalk({ lesson, teacher, level }) {
  const [data, , err] = useLoad(() => call('/speaking/live' + (lesson ? `?code=${lesson.code}&n=${lesson.n}` : '')));
  if (err) return <p className="error">{err}</p>;
  if (!data) return <Empty>Yuklanmoqda…</Empty>;
  const url = data.url + (teacher ? `&p=${teacher}` : '') + (level ? `&level=${level}` : '');
  return (
    <>
      <iframe className="spkframe" src={url} title="AI bilan jonli suhbat" allow="microphone; autoplay" />
      <p className="muted small">Mikrofon ochilmasa, <a href={url} target="_blank" rel="noopener">suhbatni alohida oynada oching</a>.</p>
    </>
  );
}

/* attemptId: shu Multilevel imtihonining Speaking qismi; baholangach onScored chaqiriladi */
export function SpeakingExam({ notify, lang, level = '', title, attemptId, onScored }) {
  const [data, reload, loadErr] = useLoad(() => call('/speaking'));
  const [exam, setExam] = useState(null); // { exam, media }
  const [shown, setShown] = useState(null);
  const [busy, setBusy] = useState(false);
  const mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);

  const start = async () => {
    setBusy(true);
    let stream;
    const ctx = new AudioContext(); // bosish paytida ochiladi, aks holda iPhone ovozni bloklaydi
    try {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) throw new Error('Bu brauzer ovoz yozishni qo‘llamaydi. Saytni Chrome yoki Safari’da oching.');
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
        .catch(() => { throw new Error('Mikrofonga ruxsat berilmadi. Brauzer sozlamalaridan ruxsat bering.'); });
      const fresh = await post('/speaking/start', { lang, level, attempt_id: attemptId });
      if (!mounted.current) throw new Error('Imtihon boshlanmadi: sahifadan chiqib ketdingiz');
      setExam({ exam: fresh, media: { stream, ctx } });
    } catch (e) {
      stream?.getTracks().forEach((t) => t.stop());
      ctx.close();
      notify(e.message, true);
    }
    setBusy(false);
  };

  if (loadErr) return <p className="error">{loadErr}</p>;
  if (!data) return <p className="muted">Yuklanmoqda…</p>;
  if (!data.enabled) return <Empty>Speaking bo‘limi hali yoqilmagan. Administrator serverda GAPIR_SECRET ni o‘rnatishi kerak.</Empty>;
  if (exam) {
    return <Runner exam={exam.exam} media={exam.media} onExit={() => setExam(null)}
      onDone={(r) => { setExam(null); setShown(r); reload(); onScored?.(); window.scrollTo(0, 0); }} />;
  }
  const mine = level ? data.items.filter((x) => x.lang === lang && x.exam === level) : data.items.filter((x) => !x.exam);
  const own = attemptId && data.items.find((x) => x.attempt_id === attemptId);
  if (own) return <SpeakingResult item={own} langs={data.langs} />;
  if (shown) return <SpeakingResult item={shown} langs={data.langs} onBack={attemptId ? null : () => setShown(null)} />;

  return (
    <>
      <div className="panel">
        <h3>{level ? `${title}: gapirish` : `Multilevel Speaking imtihoni · ${data.langs[lang]}`}</h3>
        <p className="muted">{level ? 'Rasmiy imtihondagi qismlar. Suhbatdosh va imtihon oluvchi o‘rnida AI gapiradi, signaldan keyin siz javob berasiz.' : 'Rasmiy formatdagi 4 qism, 8 topshiriq, 12 daqiqacha. Savollarni AI ovoz chiqarib o‘qiydi, signaldan keyin gapirasiz.'} Oxirida taxminiy ball, xatolar tahlili va maslahatlar chiqadi.</p>
        <div className="spkstart">
          <button className="primary" disabled={busy || !data.left} onClick={start}><Mic size={15} /> {busy ? 'Tayyorlanmoqda…' : 'Imtihonni boshlash'}</button>
          <span className="muted small">Bugun yana {data.left} ta imtihon topshirish mumkin. Audio saqlanmaydi.</span>
        </div>
      </div>
      {!attemptId && <div className="panel">
        <h3>Natijalarim</h3>
        {mine.length ? mine.map((x) => (
          <div className="minirow" key={x.id}>
            <div><b>{x.title || data.langs[x.lang]} · {total(x)}</b><p>{fmtDate(x.created_at)}</p></div>
            <Badge color={levelTone(x.exam ? 'daraja' : 'cefr', x.level)}>{x.level}</Badge>
            <button className="ghost sm" onClick={() => { setShown(x); window.scrollTo(0, 0); }}>Tahlil</button>
          </div>
        )) : <Empty>Hali speaking imtihoni topshirilmagan.</Empty>}
      </div>}
    </>
  );
}
