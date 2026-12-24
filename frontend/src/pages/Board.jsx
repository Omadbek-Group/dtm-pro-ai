import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { X, Play, Pause, SkipBack, SkipForward, RotateCcw, Volume2, VolumeX, Mic, Square, Send, ArrowRight } from 'lucide-react';
import { API, call, post } from '../api';
import { readFile } from './English';

const VOICE_WAIT = 60000; // ustoz ovozi birinchi marta yaratilayotganda shuncha kutiladi, keyin ovozsiz davom etadi
const READ_MS = 75; // ovozsiz rejimda bitta harfga ketadigan vaqt
const WRITE_PART = 0.75; // doska yozuvi gapning shu qismigacha to‘liq chiqib bo‘ladi
const MAX_ASK_MS = 45000;
const QUICK = ['Soddaroq tushuntiring', 'Misol keltiring', 'Nimani yodlab olay?']; // matni bir xil: javobi serverda bir marta tayyorlanadi, keyin hammaga darhol
const SPEEDS = [1, 1.25, 0.8];
const SILENCE = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA=';

/* Ustozning yuzi: qalam ushlagan boyo‘g‘li */
export function Owl({ size = 56 }) {
  return (
    <svg className="owl" width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <path d="M12 12l10 6h20l10-6v26a20 20 0 0 1-40 0z" fill="#2f4be0" />
      <path d="M20 40a12 12 0 0 0 24 0c-4-5-20-5-24 0z" fill="#dfe5ff" />
      <circle cx="23" cy="27" r="9" fill="#fff" /><circle cx="41" cy="27" r="9" fill="#fff" />
      <g className="owleyes"><circle cx="24" cy="28" r="4" fill="#131d4b" /><circle cx="40" cy="28" r="4" fill="#131d4b" /></g>
      <path d="M32 30l4 5-4 5-4-5z" fill="#f0a63a" />
      <path d="M48 50l10-16 4 3-10 15-5 2z" fill="#d9405a" />
    </svg>
  );
}

const Marked = ({ text }) => text.split('**').map((t, k) => (k % 2 ? <b key={k}>{t}</b> : t));

export function Lines({ board, shown, lineRef }) {
  return board.slice(0, shown).map((b, k) => (
    <div className={'bline ' + b.kind} key={k} ref={k === shown - 1 ? lineRef : null}>
      <span className="bink"><Marked text={b.text} /></span>
      {b.uz && <small className="bink">{b.uz}</small>}
    </div>
  ));
}

/* Gapni aytilayotgan joyi bo‘yicha jumlalab ko‘rsatadi */
function caption(say, part) {
  const all = say.match(/[^.!?。！？]+[.!?。！？]*\s*/g) || [say];
  let seen = 0;
  return (all.find((s) => { seen += s.length; return seen >= part * say.length; }) || all.at(-1)).trim();
}

/* Bitta <audio> hamma gaplar uchun: birinchi bosishda ochiladi, aks holda iPhone keyingilarini bloklaydi */
function useNarrator({ say, voice, playing, speed, muted, onEnd }) {
  const audio = useRef(null);
  const [part, setPart] = useState(0);
  const [loaded, setLoaded] = useState({ voice: null, silent: false }); // qaysi gapning ovozi tayyor: eski gap yangisi o‘rniga chalinmasin
  const waiting = !!voice && loaded.voice !== voice;
  const silent = !waiting && loaded.silent;
  const end = useRef(onEnd);
  end.current = onEnd;
  if (!audio.current) audio.current = new Audio();
  const unlock = () => { audio.current.src = SILENCE; audio.current.play().catch(() => {}); };

  useLayoutEffect(() => { // yangi gap; ekranga chizilishidan oldin nolga qaytadi
    const a = audio.current;
    let live = true;
    const real = () => live && !a.src.startsWith('data:'); // ochish uchun qo‘yilgan jimlik hisobga olinmaydi
    a.pause();
    setPart(0);
    if (!voice) return undefined;
    const ready = (noVoice) => live && setLoaded({ voice, silent: noVoice });
    let timer;
    Promise.race([voice(), new Promise((_, no) => { timer = setTimeout(() => no(new Error('kech')), VOICE_WAIT); })])
      .then(({ name }) => { if (live) { a.src = `${API}/media/${name}`; ready(false); } }, () => ready(true))
      .finally(() => clearTimeout(timer));
    a.ontimeupdate = () => { if (real() && a.duration) setPart(a.currentTime / a.duration); };
    a.onended = () => { if (real()) { setPart(1); end.current(); } };
    a.onerror = () => { if (real()) ready(true); };
    return () => { live = false; a.onended = null; a.onerror = null; a.ontimeupdate = null; };
  }, [voice]);

  useEffect(() => { // play / pauza
    const a = audio.current;
    if (waiting || silent || !voice) return;
    a.playbackRate = speed;
    a.muted = muted;
    if (playing) a.play().catch((e) => { if (e.name !== 'AbortError') setLoaded({ voice, silent: true }); });
    else a.pause();
  }, [voice, playing, waiting, silent, speed, muted]);

  useEffect(() => { // ovoz bo‘lmasa, o‘qish tezligida yozib boradi
    if (!silent || !playing) return undefined;
    const step = (200 * speed) / (say.length * READ_MS);
    const t = setInterval(() => setPart((p) => Math.min(1, p + step)), 200);
    return () => clearInterval(t);
  }, [silent, playing, speed, say]);
  useEffect(() => { if (silent && part >= 1) end.current(); }, [silent, part]);
  useEffect(() => () => { audio.current.pause(); audio.current.removeAttribute('src'); }, []);

  const replay = () => { audio.current.currentTime = 0; setPart(0); };
  return { part, waiting, silent, unlock, replay };
}

/* Savol: yozma yoki ovozli */
function AskBar({ onAsk, onOpen, busy }) {
  const [text, setText] = useState('');
  const [err, setErr] = useState('');
  const [rec, setRec] = useState(null);
  const recRef = useRef(null);
  useEffect(() => () => { recRef.current?.stream.getTracks().forEach((t) => t.stop()); }, []);

  const send = async (body) => {
    setErr('');
    try { await onAsk(body); setText(''); } catch (e) { setErr(e.message); }
  };
  const record = async () => {
    onOpen();
    setErr('');
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      const r = new MediaRecorder(stream, { audioBitsPerSecond: 32000 });
      const chunks = [];
      const stop = setTimeout(() => r.state !== 'inactive' && r.stop(), MAX_ASK_MS);
      r.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      r.onstop = async () => {
        clearTimeout(stop);
        stream.getTracks().forEach((t) => t.stop());
        recRef.current = null;
        setRec(null);
        const mime = (r.mimeType || 'audio/webm').split(';')[0];
        if (chunks.length) await send({ mime, data: await readFile(new Blob(chunks, { type: mime })) });
      };
      r.start();
      recRef.current = r;
      setRec(r);
    } catch {
      stream?.getTracks().forEach((t) => t.stop());
      setErr('Mikrofon ochilmadi. Ruxsat bering yoki savolingizni yozing.');
    }
  };

  return (
    <form className="askbar" onSubmit={(e) => { e.preventDefault(); if (text.trim() && !busy) send({ text: text.trim() }); }}>
      {err && <p className="error" role="alert">{err}</p>}
      <input value={rec ? '' : text} disabled={busy || !!rec} maxLength={500} aria-label="Ustozga savol" onFocus={onOpen} onChange={(e) => setText(e.target.value)}
        placeholder={rec ? 'Gapiring, eshityapman…' : busy ? 'Ustoz o‘ylayapti…' : 'Savolingiz bormi?'} />
      {rec
        ? <button type="button" className="askbtn rec" onClick={() => rec.stop()} aria-label="Savolni yuborish"><Square size={17} /></button>
        : <button type="button" className="askbtn" disabled={busy} onClick={record} aria-label="Ovozli savol berish"><Mic size={18} /></button>}
      <button className="askbtn go" disabled={busy || !text.trim()} aria-label="Yozma savolni yuborish"><Send size={17} /></button>
    </form>
  );
}

export function BoardLesson({ code, n, label, byAi, lesson, onExit, onHomework, onTalk }) {
  const { steps } = lesson;
  const url = `/lessons/${code}/${n}`;
  const [i, setI] = useState(0);
  const [started, setStarted] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [finished, setFinished] = useState(false);
  const [answer, setAnswer] = useState(null); // { question, say, board, voice }
  const [asking, setAsking] = useState(false);
  const [quickErr, setQuickErr] = useState('');
  const [speed, setSpeed] = useState(1);
  const [muted, setMuted] = useState(false);
  const box = useRef(null);
  const line = useRef(null);
  const voices = useRef(null);
  const live = useRef(true);

  // har ovoz bir marta so‘raladi; xato bo‘lgani qayta so‘raladi
  if (!voices.current) {
    const saved = [];
    voices.current = steps.map((_, k) => () => {
      saved[k] ||= call(`${url}/voice/${k}`).catch((e) => { saved[k] = null; throw e; });
      return saved[k];
    });
  }
  useEffect(() => {
    live.current = true;
    box.current.showModal();
    return () => { live.current = false; };
  }, []);

  // faqat keyingi qadam ovozi oldindan tayyorlanadi: ovoz limiti kichik, dars esa ko‘pincha oxirigacha ko‘rilmaydi
  useEffect(() => { if (started) voices.current[i]().then(() => live.current && voices.current[i + 1]?.()).catch(() => {}); }, [started, i]);

  const now = answer || steps[i];
  const go = (k) => { setAnswer(null); setFinished(false); setI(k); setPlaying(true); };
  const done = () => {
    if (answer) { setPlaying(false); return; }
    if (i < steps.length - 1) setI(i + 1);
    else { setPlaying(false); setFinished(true); }
  };
  const talk = useNarrator({ say: now.say, voice: started ? (answer ? answer.voice : voices.current[i]) : null, playing, speed, muted, onEnd: done });
  const shown = answer ? answer.board.length : !started || talk.waiting ? 0 : Math.max(1, Math.min(now.board.length, Math.ceil((talk.part / WRITE_PART) * now.board.length)));
  useEffect(() => { line.current?.scrollIntoView({ block: 'center', behavior: 'smooth' }); }, [shown, i, answer, asking]);

  const ask = async (body) => {
    setAsking(true);
    try {
      const a = await post(`${url}/ask`, { step: i, ...body });
      if (!live.current) return;
      const voice = () => post('/lessons/say', { subject: lesson.subject, text: a.say, sig: a.sig });
      // yozma savolga javob yozma chiqadi, ovozi tugma bilan so‘raladi: har javob ovozi limitdan yeydi
      setAnswer(body.text ? { ...a, voice: () => Promise.reject(new Error('ovozsiz')), aloud: voice } : { ...a, voice });
      setStarted(true);
      setPlaying(true);
    } finally { if (live.current) setAsking(false); }
  };
  const begin = () => { talk.unlock(); setStarted(true); setPlaying(true); };

  return (
    <dialog className="lesson" ref={box} aria-label={lesson.title} onCancel={(e) => { e.preventDefault(); onExit(); }}>
      <header className="lhead">
        <button className="iconbtn" onClick={onExit} aria-label="Darsdan chiqish"><X size={18} /></button>
        <div><small>{label}</small><b>{lesson.title}</b></div>
      </header>

      <main className="board">
        <h1>{lesson.title}</h1>
        {!started ? (
          <div className="lstart">
            <Owl size={104} />
            <p>{lesson.goal}</p>
            <button className="primary big" onClick={begin}><Play size={18} /> Darsni boshlash</button>
            <button className="ghost" onClick={onTalk}><Mic size={16} /> Ovozli ustoz bilan gaplashib o‘rganish</button>
            <small className="muted">{steps.length} qadam, ovozli tushuntirish. Xohlagan joyda to‘xtatib savol bering.</small>
            {byAi && <small className="warn small">Bu darsni sun’iy intellekt tuzgan, xato bo‘lishi mumkin. Sana va nomlarni darslikdan tekshirib oling.</small>}
          </div>
        ) : (
          <>
            {steps.slice(0, i + 1).map((s, k) => {
              const writing = k === i && !answer;
              return <section key={k}><Lines board={s.board} shown={writing ? shown : s.board.length} lineRef={writing ? line : null} /></section>;
            })}
            {answer && (
              <section className="banswer" key="answer">
                <p className="bquestion">{answer.question || 'Savolingiz'}</p>
                <Lines board={answer.board} shown={shown} lineRef={line} />
              </section>
            )}
          </>
        )}
      </main>

      {started && (
        <footer className="lfoot">
          <div className="lsay" aria-live="polite">
            <Owl size={46} />
            <p>{asking ? 'Savolingizni o‘ylab ko‘ryapman…' : talk.waiting ? (answer ? answer.say : 'Bir soniya, bo‘r olyapman…') : finished ? 'Barakalla! Endi asosiy so‘zlarni takrorlab, kichik testni yechamiz.' : caption(now.say, talk.part)}</p>
          </div>
          {answer?.aloud && !asking && <button className="ghost sm" onClick={() => { setAnswer({ ...answer, voice: answer.aloud, aloud: null }); setPlaying(true); }}><Volume2 size={16} /> Javobni ovozda eshitish</button>}
          {talk.silent && !asking && !answer?.aloud && <p className="muted small lsilent">Ovoz hozir chiqmadi, matnini o‘qib boring.</p>}
          <div className="lsteps" role="progressbar" aria-label="Dars qadamlari" aria-valuemin={1} aria-valuemax={steps.length} aria-valuenow={i + 1}>
            {steps.map((_, k) => <i key={k}><em style={{ width: `${(k < i || finished ? 1 : k > i ? 0 : answer ? 1 : talk.part) * 100}%` }} /></i>)}
          </div>
          <div className="lctl">
            <button onClick={() => go(Math.max(0, i - 1))} disabled={i === 0} aria-label="Oldingi qadam"><SkipBack size={18} /></button>
            <button onClick={() => { talk.replay(); setFinished(false); setPlaying(true); }} aria-label="Shu joyini qaytarish"><RotateCcw size={17} /></button>
            {finished
              ? <button className="main" onClick={onHomework}>Mashq <ArrowRight size={18} /></button>
              : answer && !playing
                ? <button className="main" onClick={() => go(i)}>Davom <ArrowRight size={18} /></button>
                : <button className="main" onClick={() => setPlaying(!playing)} aria-label={playing ? 'Pauza' : 'Davom ettirish'}>{playing ? <Pause size={20} /> : <Play size={20} />}</button>}
            <button onClick={() => go(i + 1)} disabled={i === steps.length - 1} aria-label="Keyingi qadam"><SkipForward size={18} /></button>
            <button onClick={() => setMuted(!muted)} aria-label={muted ? 'Ovozni yoqish' : 'Ovozni o‘chirish'}>{muted ? <VolumeX size={18} /> : <Volume2 size={18} />}</button>
            <button onClick={() => setSpeed(SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length])} aria-label={`Tezlik ${speed}`}>{speed}x</button>
          </div>
          {!playing && !answer && !asking && (
            <div className="lquick">{QUICK.map((q) => <button className="ghost sm" key={q} onClick={() => ask({ text: q }).then(() => setQuickErr(''), (e) => setQuickErr(e.message))}>{q}</button>)}
              {quickErr && <p className="error" role="alert">{quickErr}</p>}</div>
          )}
          <AskBar onAsk={ask} onOpen={() => setPlaying(false)} busy={asking} />
        </footer>
      )}
    </dialog>
  );
}
