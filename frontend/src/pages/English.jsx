import React, { useEffect, useRef, useState } from 'react';
import { Headphones, BookOpen, Play, Square, Trash2, Plus, Upload, Sparkles } from 'lucide-react';
import { API, call, post, del } from '../api';
import { Badge, Empty, RichText, Table } from '../ui';

export const num = (n) => (n == null ? '—' : String(n).replace('.', ','));
export const readFile = (file) => new Promise((res, rej) => {
  const r = new FileReader();
  r.onload = () => res(r.result);
  r.onerror = () => rej(new Error('Faylni o‘qib bo‘lmadi'));
  r.readAsDataURL(file);
});

/* ───────── Listening: audio fayl yoki (audio bo‘lmasa) brauzer ovozi bilan skriptni o‘qish ───────── */
function speakers(text) {
  return String(text || '').split('\n').map((l) => l.trim()).filter(Boolean).map((l) => {
    const m = l.match(/^([A-Z][\w .'-]{0,24}):\s*(.+)$/);
    return m ? { who: m[1], say: m[2] } : { who: '', say: l };
  });
}

export function ListenPlayer({ passage, storeKey, maxPlays = 2 }) {
  const key = `plays_${storeKey}_${passage.id}`;
  const [plays, setPlays] = useState(() => Number(localStorage.getItem(key) || 0));
  const [playing, setPlaying] = useState(false);
  const audio = useRef(null);
  const left = maxPlays - plays;

  useEffect(() => () => { window.speechSynthesis?.cancel(); audio.current?.pause(); }, []);

  const count = () => { const n = plays + 1; setPlays(n); localStorage.setItem(key, String(n)); };
  const stop = () => { window.speechSynthesis?.cancel(); audio.current?.pause(); setPlaying(false); };

  const play = () => {
    if (left <= 0 || playing) return;
    count();
    setPlaying(true);
    if (passage.audio) {
      const a = new Audio(`${API}/media/${passage.audio}`);
      audio.current = a;
      a.onended = () => setPlaying(false);
      a.onerror = () => setPlaying(false);
      a.play().catch(() => setPlaying(false));
      return;
    }
    const synth = window.speechSynthesis;
    if (!synth) { setPlaying(false); return; }
    const voices = synth.getVoices().filter((v) => /^en/i.test(v.lang));
    const pick = (i) => voices.length ? voices[i % voices.length] : null;
    const who = {};
    const lines = speakers(passage.body);
    lines.forEach((ln, i) => {
      if (!(ln.who in who)) who[ln.who] = Object.keys(who).length;
      const u = new SpeechSynthesisUtterance(ln.say);
      const v = pick(who[ln.who] * 3);
      if (v) u.voice = v;
      u.lang = v?.lang || 'en-GB';
      u.rate = 0.92;
      u.pitch = who[ln.who] % 2 ? 1.15 : 0.95;
      if (i === lines.length - 1) u.onend = () => setPlaying(false);
      synth.speak(u);
    });
  };

  return (
    <div className="listen">
      <Headphones size={20} />
      <div>
        <b>{passage.title}</b>
        <small className="muted">
          {passage.audio ? 'Audio yozuv' : 'Matnni brauzer ovoz chiqarib o‘qiydi (ingliz tili)'} · {left > 0 ? `yana ${left} marta tinglash mumkin` : 'tinglash imkoniyati tugadi'}
        </small>
      </div>
      {playing
        ? <button className="ghost" onClick={stop}><Square size={14} /> To‘xtatish</button>
        : <button className="primary" onClick={play} disabled={left <= 0}><Play size={14} /> Tinglash</button>}
    </div>
  );
}

export function ReadingText({ passage }) {
  return (
    <div className="passage">
      <div className="passagehead"><BookOpen size={16} /> <b>{passage.title}</b>{passage.level && <Badge>{passage.level}</Badge>}</div>
      <RichText as="div" className="passagebody" text={passage.body} />
    </div>
  );
}

/* ───────── Yozma ishning avtomatik taxmini ───────── */
export function AutoEstimate({ auto, kind }) {
  if (!auto) return null;
  return (
    <div className="autoest">
      <div className="autohead">
        <Sparkles size={16} />
        <b>Avtomatik taxmin: {kind === 'ielts' ? `Band ${num(auto.band)}` : `${auto.score} / 100`}</b>
        <small className="muted">{auto.stats.words} so‘z · {auto.stats.paragraphs} paragraf · {auto.stats.sentences} gap</small>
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
          <div key={n} className="bandcard">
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
    <div className="panel">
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
                <td>{p.section === 'listening' ? (p.audio ? 'MP3' : 'brauzer ovozi') : '—'}</td>
                <td><button className="ghost sm danger" onClick={() => remove(p)}><Trash2 size={13} /></button></td>
              </tr>
            ))}
          </tbody>
        </Table>
      ) : <Empty>Hali matn qo‘shilmagan.</Empty>}
    </div>
  );
}
