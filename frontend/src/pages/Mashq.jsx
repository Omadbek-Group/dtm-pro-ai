import React, { useEffect, useRef, useState } from 'react';
import { Check, Eye } from 'lucide-react';
import { call, post } from '../api';
import { Empty, RichText, Yuk } from '../ui';
import { tebran } from '../motion';
import { chal } from '../tovush';
import Javob from '../Javob';
import { Lines, Owl } from './Board';
import { useLoad } from './Student';

const SIGNS = ['√', '²', '³', '·', '±', 'π', '°'];

/* Yozma ish: o‘quvchi yozadi, AI ustoz xatosini topib tushuntiradi */
export function WriteWork({ url, label, placeholder, signs }) {
  const [text, setText] = useState('');
  const [reply, setReply] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const box = useRef(null);
  const send = async () => {
    setBusy(true); setErr('');
    try { setReply(await post(url, { text: text.trim() })); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  const add = (s) => {
    const { selectionStart: a, selectionEnd: b } = box.current;
    setText(text.slice(0, a) + s + text.slice(b));
    box.current.focus();
    requestAnimationFrame(() => box.current?.setSelectionRange(a + s.length, a + s.length));
  };
  const short = text.trim().length < 10;
  return (
    <div className="work">
      <label>{label}<textarea ref={box} rows={6} maxLength={3000} value={text} placeholder={placeholder} onChange={(e) => setText(e.target.value)} /></label>
      <div className="workfoot">
        {signs && <span className="signs">{SIGNS.map((s) => <button key={s} type="button" onClick={() => add(s)} aria-label={`${s} belgisini qo‘shish`}>{s}</button>)}</span>}
        <button type="button" className="ghost" disabled={busy || short} onClick={send}>{busy ? 'Ustoz o‘qiyapti…' : 'Ustoz tekshirsin'}</button>
      </div>
      {err && <p className="error" role="alert">{err}</p>}
      {reply && <div className="workreply" role="status"><Owl size={54} /><div><p>{reply.say}</p><div className="workboard"><Lines board={reply.board} shown={reply.board.length} /></div></div></div>}
    </div>
  );
}

export function MashqPage({ user, notify }) {
  const [home, reload, err] = useLoad(() => call('/mashq'));
  const [topic, setTopic] = useState('tenglama');
  const [level, setLevel] = useState(user.study_level || 1);
  const [task, setTask] = useState(undefined); // undefined — yuklanmoqda, null — hammasi yechilgan
  const [answer, setAnswer] = useState('');
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [qator, setQator] = useState(0);      // ketma-ket to‘g‘ri javoblar

  const next = (skip = '') => {
    setTask(undefined); setRes(null); setAnswer('');
    return call(`/mashq/next?topic=${topic}&level=${level}&skip=${skip}`).then((r) => setTask(r.task)).catch((e) => notify(e.message, true));
  };
  useEffect(() => { next(); }, [topic, level]); // eslint-disable-line react-hooks/exhaustive-deps

  const check = async (value) => {
    setBusy(true); chal('bos');
    try {
      const r = await post('/mashq/' + task.id, { answer: value });
      setRes({ ...r, asked: !value }); setQator(r.ok ? qator + 1 : 0); reload();
      if (value) tebran(r.ok);
    } catch (e) { notify(e.message, true); }
    setBusy(false);
  };
  if (err) return <p className="error">{err}</p>;
  if (!home) return <Yuk />;
  const closed = res?.ok || res?.solution;
  return (
    <div className="mashq">
      <div className="mtopics" role="group" aria-label="Mavzu">
        {home.topics.map((t) => (
          <button key={t.id} aria-pressed={t.id === topic} onClick={() => setTopic(t.id)}>
            <b>{t.name}</b><small>{t.done} / {t.total} yechilgan</small><i style={{ width: `${(t.done / t.total) * 100}%` }} />
          </button>
        ))}
      </div>
      <div className="seg" role="group" aria-label="Daraja">
        {home.levels.map((l) => <button key={l.value} className={l.value === level ? 'on' : ''} aria-pressed={l.value === level} onClick={() => setLevel(l.value)}>{l.name}</button>)}
      </div>

      {task === null && <Empty>Bu mavzudagi hamma masalani yechdingiz. Boshqa mavzuni tanlang.</Empty>}
      {task && (
        <article className="sheet" key={task.id}>
          <small>{task.level_name} daraja</small>
          <RichText as="h3" text={task.prompt} translate="yes" />
          {home.ai && <WriteWork signs url={`/mashq/${task.id}/work`} label="Yechimingiz (ixtiyoriy)" placeholder="Yechimni qadam-baqadam yozing. Ustoz xatoni topib beradi." />}
          <form className={'manswer' + (res?.ok ? ' right' : res ? ' wrong' : '')} key={res && !res.ok ? 'x' + answer : 'a'} onSubmit={(e) => { e.preventDefault(); check(answer.trim()); }}>
            <label>{task.answers > 1 ? 'Javoblar' : 'Javob'}
              <input value={answer} maxLength={200} required readOnly={!!closed} autoComplete="off" placeholder={task.answers > 1 ? 'Masalan: 2 va −5' : 'Masalan: 2,5'} onChange={(e) => { setAnswer(e.target.value); if (!closed) setRes(null); }} /></label>
            {!closed && <button className="primary" disabled={busy || !answer.trim()}><Check size={17} /> Tekshirish</button>}
          </form>
          <div role="status">
            {res && !res.ok && !res.solution && <p className="msay bad"><b>Hali to‘g‘ri emas.</b> Hisobni yana bir tekshirib, qayta yozing.</p>}
            {res?.solution && <div className="msolution"><b>Yechim</b><RichText as="p" text={res.solution} translate="yes" /></div>}
            {closed && <Javob ok={!!res.ok} korildi={res.asked} qator={qator} title={res.asked ? 'Yechimni o‘qib chiqing' : 'Hechqisi yo‘q!'} next="Keyingi masala" onNext={() => next(task.id)}>
              <p>{res.ok || res.asked ? 'Javob' : 'To‘g‘ri javob'}: <strong>{res.answer}</strong></p>
            </Javob>}
          </div>
          {!closed && (
            <div className="mlinks">
              <button className="link" disabled={busy} onClick={() => check('')}><Eye size={16} /> Yechimni ko‘rsatish</button>
              <button className="link" onClick={() => next(task.id)}>Boshqa masala</button>
            </div>
          )}
        </article>
      )}
    </div>
  );
}
