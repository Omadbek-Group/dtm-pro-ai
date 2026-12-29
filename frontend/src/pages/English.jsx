import React, { useEffect, useRef, useState } from 'react';
import { Headphones, BookOpen, Play, Square, Trash2, Plus, Upload, Sparkles } from 'lucide-react';
import { API, call, post, del } from '../api';
import { Badge, Empty, RichText, sk, Table } from '../ui';
import { Fixes } from './Daraja';
import { SPEECH_LANG, voicesFor } from '../ovoz';

export const num = (n) => (n == null ? '—' : String(n).replace('.', ','));
export const readFile = (file) => new Promise((res, rej) => {
  const r = new FileReader();
  r.onload = () => res(r.result);
  r.onerror = () => rej(new Error('Faylni o‘qib bo‘lmadi'));
  r.readAsDataURL(file);
});

export const textFile = (text, name) => new File([text], name, { type: 'text/plain' });

/* Telefon rasmi katta bo‘ladi, yuklashdan oldin kichraytiriladi */
export async function shrinkPhoto(file, side = 1800) {
  let data = await readFile(file);
  let filename = file.name;
  if (file.size > 1024 * 1024) {
    const img = await createImageBitmap(file, { imageOrientation: 'from-image' }).catch(() => { throw new Error(`«${file.name}» rasmini ochib bo‘lmadi. JPG yoki PNG yuklang`); });
    const k = Math.min(1, side / Math.max(img.width, img.height));
    const c = Object.assign(document.createElement('canvas'), { width: Math.round(img.width * k), height: Math.round(img.height * k) });
    const g = c.getContext('2d');
    g.fillStyle = '#fff';
    g.fillRect(0, 0, c.width, c.height);
    g.drawImage(img, 0, 0, c.width, c.height);
    data = c.toDataURL('image/jpeg', 0.85);
    filename = 'surat.jpg';
  }
  return { filename, data };
}

/* Savol surati. Qaytaradi: savol matniga qo‘yiladigan belgi */
export const uploadPhoto = async (file) => (await post('/teacher/media', await shrinkPhoto(file))).marker;

/* ───────── Listening: audio fayl, AI ovozi yoki (ular bo‘lmasa) brauzer ovozi ───────── */
const VOICE_WAIT = 60000;      // AI ovozi shuncha kutiladi, keyin brauzer ovozi
function speakers(text) {
  return String(text || '').split('\n').map((l) => l.trim()).filter(Boolean).map((l) => {
    const m = l.match(/^([\p{Lu}\p{Lo}][\p{L}\p{N} .'-]{0,24}(?=:)|\p{Script=Han}{1,5}(?=：))[:：]\s*(.+)$/u);
    return m ? { who: m[1], say: m[2] } : { who: '', say: l };
  });
}

const WAVE = Array.from({ length: 56 }, (_, i) => 24 + Math.round(76 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.31))));      // to‘lqin chizig‘i: bezak, tovushning o‘zi emas

export function ListenPlayer({ passage, storeKey, maxPlays = 2 }) {
  const key = `plays_${storeKey}_${passage.id}`;
  const [plays, setPlays] = useState(() => Number(localStorage.getItem(key) || 0));
  const [playing, setPlaying] = useState(false);
  const [files, setFiles] = useState(passage.audio ? [passage.audio] : passage.voices ? null : []);   // null — tayyorlanmoqda, [] — brauzer ovozi
  const [err, setErr] = useState('');
  const audio = useRef(null);
  const left = maxPlays - plays;
  const lang = passage.lang || 'en';

  useEffect(() => () => { window.speechSynthesis?.cancel(); audio.current?.pause(); }, []);
  useEffect(() => {
    if (passage.audio || !passage.voices) return undefined;
    let live = true;
    const late = setTimeout(() => { live = false; setFiles([]); }, VOICE_WAIT);
    (async () => {
      const names = [];
      for (let n = 0; n < passage.voices && live; n += 1) names.push((await call(`/attempts/${storeKey}/voice/${passage.id}/${n}`)).name);
      if (live) setFiles(names);
    })().catch(() => { if (live) setFiles([]); }).finally(() => clearTimeout(late));
    return () => { live = false; clearTimeout(late); };
  }, [passage.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const count = () => { const n = plays + 1; setPlays(n); localStorage.setItem(key, String(n)); };
  const stop = () => { window.speechSynthesis?.cancel(); audio.current?.pause(); setPlaying(false); };
  const fail = (text) => { stop(); setErr(text); };

  const playFiles = () => {
    const a = new Audio();
    audio.current = a;
    let i = 0;
    const next = () => { a.src = `${API}/media/${files[i]}`; return a.play(); };
    a.onended = () => { i += 1; if (i < files.length) next().catch(() => setPlaying(false)); else setPlaying(false); };
    next().then(count).catch(() => fail('Audio ochilmadi. Internetni tekshirib, qayta bosing.'));
  };
  const playBrowser = () => {
    const none = 'Bu qurilmada shu til uchun ovoz yo‘q. Saytni Chrome yoki Safari’da oching.';
    const synth = window.speechSynthesis;
    const every = synth?.getVoices() || [];
    const voices = voicesFor(lang);
    if (!synth || (every.length && !voices.length)) { fail(none); return; }
    const who = {};
    const lines = speakers(passage.body);
    let started = false;
    lines.forEach((ln, i) => {
      if (!(ln.who in who)) who[ln.who] = Object.keys(who).length;
      const u = new SpeechSynthesisUtterance(ln.say);
      const v = voices[who[ln.who] % voices.length];
      if (v) u.voice = v;
      u.lang = v?.lang || SPEECH_LANG[lang];
      u.rate = 0.92;
      u.pitch = who[ln.who] % 2 ? 1.15 : 0.95;
      if (i === 0) u.onstart = () => { started = true; count(); };
      if (i === lines.length - 1) u.onend = () => setPlaying(false);
      synth.speak(u);
    });
    setTimeout(() => { if (!started) fail(none); }, 5000);
  };
  const play = () => {
    if (left <= 0 || playing || !files) return;
    setErr('');
    setPlaying(true);
    if (files.length) playFiles(); else playBrowser();
  };

  return (
    <div className={'listen' + (playing ? ' on' : '')}>
      <span className="wave" aria-hidden="true">{WAVE.map((h, i) => <i key={i} style={{ '--h': h + '%', '--d': (i % 7) * -0.13 + 's' }} />)}</span>
      <div>
        <b>{passage.title}</b>
        <small className="muted">
          {!files ? 'Ovoz tayyorlanmoqda, bir necha soniya kuting' : files.length ? 'Audio yozuv' : 'Matnni brauzer ovoz chiqarib o‘qiydi'} · {left > 0 ? `yana ${left} marta tinglash mumkin` : 'tinglash imkoniyati tugadi'}
        </small>
        {err && <small className="error" role="alert">{err}</small>}
      </div>
      {playing
        ? <button className="ghost" onClick={stop}><Square size={14} /> To‘xtatish</button>
        : <button className="primary" onClick={play} disabled={left <= 0 || !files}><Play size={14} /> Tinglash</button>}
    </div>
  );
}

export function ReadingText({ passage }) {
  return (
    <div className="passage">
      <div className="passagehead"><BookOpen size={16} /> <b>{passage.title}</b>{passage.level && <Badge>{passage.level}</Badge>}</div>
      {passage.body && <RichText as="div" className="passagebody" text={passage.body} />}
    </div>
  );
}

/* ───────── Yozma ishning avtomatik taxmini ───────── */
export function AutoEstimate({ auto, kind, max }) {
  if (!auto) return null;
  if (auto.ai) {
    return (
      <div className="autoest">
        <div className="autohead"><Sparkles size={16} /><b>AI bahosi: {num(auto.ai.score)} / {num(auto.ai.max)}</b><small className="muted">taxminiy, rasmiy natija emas</small></div>
        <p>{auto.ai.comment}</p>
        <Fixes mistakes={auto.ai.mistakes} tips={auto.ai.tips} />
      </div>
    );
  }
  if (kind === 'daraja') return <p className="muted small">Hozircha taxmin: {num(Math.round(auto.score * max) / 100)} / {max}. Matnda {auto.stats.words} {['zh', 'ko'].includes(auto.lang) ? 'belgi' : 'so‘z'}.</p>;
  return (
    <div className="autoest">
      <div className="autohead">
        <Sparkles size={16} />
        <b>Avtomatik taxmin: {kind === 'ielts' ? `Band ${num(auto.band)}` : auto.max ? `${auto.points} / ${auto.max} ball` : `${num(auto.score)} / 100`}</b>
        <small className="muted">{auto.stats.words} {auto.lang === 'zh' ? 'belgi' : 'so‘z'} · {auto.stats.paragraphs} paragraf · {auto.stats.sentences} gap</small>
      </div>
      <div className="critrow">
        {auto.criteria.map((c) => <span key={c.key}><small>{c.name}</small><b>{num(c.band)}</b></span>)}
      </div>
      {auto.tips?.length > 0 && <ul className="tips">{auto.tips.map((t) => <li key={t}>{t}</li>)}</ul>}
      <small className="muted">{auto.note}</small>
    </div>
  );
}

export function WritingFiles({ files }) {
  if (!files?.length) return null;
  // maxfiy suratlar imzolangan havola bilan keladi (/api/media/…?exp=…&sig=…)
  const url = (f) => (f.startsWith('/api/') ? API.replace(/\/api$/, '') + f : `${API}/media/${f}`);
  return (
    <div className="wfiles">
      {files.map((f) => <a key={f} href={url(f)} target="_blank" rel="noreferrer"><img src={url(f)} alt="yozma ish surati" /></a>)}
    </div>
  );
}

/* ───────── Natija: IELTS bandlari ───────── */
export function IeltsBands({ breakdown, overall }) {
  const get = (n) => breakdown.find((b) => b.name === n);
  return (
    <div className="bands">
      {['Listening', 'Reading', 'Writing'].map((n) => {
        const b = get(n);
        return (
          <div key={n} className={'bandcard' + sk(n.toLowerCase())}>
            <small>{n}</small>
            <b>{b ? num(b.band) : '—'}</b>
            <span className="muted small">{b?.total ? `${b.correct} / ${b.total} to‘g‘ri` : b?.auto ? 'taxminiy (avtomatik)' : b ? 'o‘qituvchi bahosi' : 'topshirilmagan'}</span>
          </div>
        );
      })}
      <div className="bandcard total"><small>Overall</small><b>{num(overall)}</b><span className="small">Speaking hisobga olinmagan</span></div>
    </div>
  );
}

/* ───────── O‘qituvchi: Reading / Listening matnlari ───────── */
const emptyQ = () => ({ qtype: 'mcq', prompt: '', options: ['', '', '', ''], answer: 'A' });

export function PassagesAdmin({ notify }) {
  const [list, setList] = useState(null);
  const [f, setF] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = () => call('/teacher/passages').then(setList).catch((e) => notify(e.message, true));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const start = (section) => setF({ section, title: '', body: '', audio: '', level: 'B1', questions: [emptyQ()] });
  const setQ = (i, patch) => setF({ ...f, questions: f.questions.map((q, j) => (j === i ? { ...q, ...patch } : q)) });
  const uploadAudio = async (file) => {
    if (!file) return;
    setBusy(true);
    try { const r = await post('/teacher/audio', { filename: file.name, data: await readFile(file) }); setF((x) => ({ ...x, audio: r.name })); notify('Audio yuklandi.'); } catch (e) { notify(e.message, true); }
    setBusy(false);
  };
  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const questions = f.questions.map((q) => (q.qtype === 'text' ? { qtype: 'text', prompt: q.prompt, answer: q.answer } : q));
      const r = await post('/teacher/passages', { ...f, questions });
      notify(r.message); setF(null); load();
    } catch (er) { notify(er.message, true); }
    setBusy(false);
  };
  const remove = async (p) => {
    if (!window.confirm(`«${p.title}» matni va uning ${p.questions.length} ta savoli o‘chirilsinmi?`)) return;
    try { const r = await del('/teacher/passages/' + p.id); notify(r.message); load(); } catch (e) { notify(e.message, true); }
  };

  return (
    <div className="panel" translate="no">
      <div className="panelhead">
        <h3>Reading va Listening matnlari (IELTS / Multilevel)</h3>
        <div className="quick">
          <button className="ghost" onClick={() => start('reading')}><BookOpen size={15} /> Reading matni</button>
          <button className="ghost" onClick={() => start('listening')}><Headphones size={15} /> Listening</button>
        </div>
      </div>
      <p className="muted small">Har bir matnga bir nechta savol bog‘lanadi: test (A–D, TRUE/FALSE/NOT GIVEN) yoki bo‘sh joyni yozib to‘ldirish. Listening uchun MP3 yuklang; audio bo‘lmasa, skript matnini yozing — brauzer uni ovoz chiqarib o‘qiydi («Ism: gap» ko‘rinishida yozilsa, har xil ovozlar bilan).</p>

      {f && (
        <form className="form passageform" onSubmit={save}>
          <div className="row3">
            <label>Sarlavha<input required minLength={2} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder={f.section === 'reading' ? 'The history of tea' : 'Part 1 · Booking a hotel'} /></label>
            <label>Daraja<select value={f.level} onChange={(e) => setF({ ...f, level: e.target.value })}>{['A2', 'B1', 'B2', 'C1'].map((l) => <option key={l}>{l}</option>)}</select></label>
            {f.section === 'listening' && (
              <label>Audio (MP3, 20 MB gacha){f.audio && ' ✓'}
                <input type="file" accept=".mp3,.m4a,.ogg,.wav,audio/*" onChange={(e) => uploadAudio(e.target.files[0])} />
              </label>
            )}
          </div>
          <label>{f.section === 'reading' ? 'Matn' : 'Skript (audio matni)'}<textarea rows={8} value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })} placeholder={f.section === 'reading' ? 'Matnni shu yerga qo‘ying…' : 'Receptionist: Good morning…\nStudent: Hi, I’d like to…'} /></label>
          <h4>Savollar ({f.questions.length})</h4>
          {f.questions.map((q, i) => (
            <div className="pq" key={i}>
              <div className="row3">
                <label>{i + 1}-savol turi<select value={q.qtype} onChange={(e) => setQ(i, e.target.value === 'text' ? { qtype: 'text', answer: '' } : { qtype: 'mcq', answer: 'A' })}>
                  <option value="mcq">Test (variantli)</option><option value="text">Bo‘sh joyni yozish</option>
                </select></label>
                <label className="span2">Savol<input required value={q.prompt} onChange={(e) => setQ(i, { prompt: e.target.value })} placeholder={q.qtype === 'text' ? 'The museum opens at ______ a.m.' : 'What is the main idea of paragraph 2?'} /></label>
              </div>
              {q.qtype === 'mcq' ? (
                <div className="pqopts">
                  {q.options.map((o, j) => (
                    <label key={j} className={q.answer === String.fromCharCode(65 + j) ? 'right' : ''}>
                      <input type="radio" name={`ans${i}`} checked={q.answer === String.fromCharCode(65 + j)} onChange={() => setQ(i, { answer: String.fromCharCode(65 + j) })} />
                      {String.fromCharCode(65 + j)}<input value={o} onChange={(e) => setQ(i, { options: q.options.map((x, k) => (k === j ? e.target.value : x)) })} />
                    </label>
                  ))}
                  <button type="button" className="ghost sm" onClick={() => setQ(i, { options: ['TRUE', 'FALSE', 'NOT GIVEN'], answer: 'A' })}>TRUE / FALSE / NOT GIVEN</button>
                </div>
              ) : (
                <label>To‘g‘ri javob (bir nechta yozilishi bo‘lsa | bilan: 18|eighteen)<input required value={q.answer} onChange={(e) => setQ(i, { answer: e.target.value })} /></label>
              )}
              {f.questions.length > 1 && <button type="button" className="ghost sm danger" onClick={() => setF({ ...f, questions: f.questions.filter((_, j) => j !== i) })}><Trash2 size={13} /> Savolni olib tashlash</button>}
            </div>
          ))}
          <div className="formfoot">
            <button type="button" className="ghost" onClick={() => setF({ ...f, questions: [...f.questions, emptyQ()] })}><Plus size={15} /> Savol qo‘shish</button>
            <span>
              <button type="button" className="ghost" onClick={() => setF(null)}>Bekor qilish</button>{' '}
              <button className="primary" disabled={busy}><Upload size={15} /> {busy ? 'Saqlanmoqda…' : 'Saqlash'}</button>
            </span>
          </div>
        </form>
      )}

      {list == null ? <p className="muted">Yuklanmoqda…</p> : list.length ? (
        <Table className="compact">
          <thead><tr><th>Bo‘lim</th><th>Sarlavha</th><th>Daraja</th><th>Savollar</th><th>Audio</th><th /></tr></thead>
          <tbody>
            {list.map((p) => (
              <tr key={p.id}>
                <td><Badge color={p.section === 'reading' ? 'indigo' : 'teal'}>{p.section === 'reading' ? 'Reading' : 'Listening'}</Badge></td>
                <td><b>{p.title}</b>{p.source === 'namuna' && <small className="muted"> · namuna</small>}</td>
                <td>{p.level || '—'}</td>
                <td>{p.questions.length}</td>
                <td>{p.section === 'listening' ? (p.audio ? 'MP3' : 'AI yoki brauzer ovozi') : '—'}</td>
                <td><button className="ghost sm danger" onClick={() => remove(p)}><Trash2 size={13} /></button></td>
              </tr>
            ))}
          </tbody>
        </Table>
      ) : <Empty>Hali matn qo‘shilmagan.</Empty>}
    </div>
  );
}
