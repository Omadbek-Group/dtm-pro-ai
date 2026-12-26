import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, Check, GraduationCap } from 'lucide-react';
import { call, post } from '../api';
import { Empty, KIND, RichText } from '../ui';
import { speller } from '../alifbo';

/* Imtihonda xato qilingan savollar bittalab qayta chiqadi; to‘g‘ri topilgani ro‘yxatdan tushadi.
   Har bir imtihon turining xatolari alohida turadi. */
export function MistakesPage({ kind: opened, notify, onLearn }) {
  const [kind, setKind] = useState(opened);
  const [subject, setSubject] = useState('');
  const [d, setD] = useState(null);
  const [answer, setAnswer] = useState('');
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');

  const turn = useRef(0);      // tez almashtirilganda oldingi imtihonning kechikkan javobi chiqib qolmasin
  const next = (skip = 0) => {
    const mine = ++turn.current;
    return call(`/me/mistakes?kind=${kind}&subject=${encodeURIComponent(subject)}&skip=${skip}`).then((r) => {
      if (mine !== turn.current) return;
      if (!kind && r.kinds.length) { setKind(r.kinds[0].kind); return; }
      setD(r); setRes(null); setAnswer('');
    }).catch((e) => setErr(e.message));
  };
  useEffect(() => { next(); }, [kind, subject]); // eslint-disable-line react-hooks/exhaustive-deps

  const q = d?.question;
  const send = async (value) => {
    if (busy || res) return;
    const mine = turn.current;
    setBusy(true); setAnswer(value);
    try { const r = await post('/me/mistakes/' + q.id, { answer: value }); if (mine === turn.current) setRes(r); } catch (e) { notify(e.message, true); setAnswer(''); }
    setBusy(false);
  };
  if (err) return <p className="error">{err}</p>;
  if (!d) return <p className="muted">Yuklanmoqda…</p>;
  if (!d.kinds.length) return <Empty>Tuzatilmagan xatongiz yo‘q. Imtihon ishlang: xato qilgan savollaringiz shu yerda yig‘iladi.</Empty>;
  const say = q && speller(q.subject, q);
  const label = (k) => KIND[k]?.label || k;
  const tabs = Object.keys(KIND).map((k) => d.kinds.find((x) => x.kind === k) || (k === kind && { kind: k, count: 0 })).filter(Boolean);
  return (
    <div className="mashq">
      <div className="seg" role="group" aria-label="Imtihon turi">
        {tabs.map((t) => <button key={t.kind} className={t.kind === kind ? 'on' : ''} aria-pressed={t.kind === kind} onClick={() => { setKind(t.kind); setSubject(''); }}>{label(t.kind)} <small>{t.count}</small></button>)}
      </div>
      <div className="filters">
        <select value={subject} onChange={(e) => setSubject(e.target.value)} aria-label="Fan">
          <option value="">Hamma fanlar ({d.subjects.reduce((n, s) => n + s.count, 0)})</option>
          {subject && !d.subjects.some((s) => s.subject === subject) && <option value={subject}>{subject} (0)</option>}
          {d.subjects.map((s) => <option key={s.subject} value={s.subject}>{s.name} ({s.count})</option>)}
        </select>
      </div>
      {!q && <Empty>{label(kind)}: {subject ? 'bu fandagi' : 'bu imtihondagi'} hamma xatoni tuzatdingiz. {subject ? 'Boshqa fanni' : 'Boshqa imtihonni'} tanlang.</Empty>}
      {q && (
        <article className="sheet" key={q.id}>
          <small>{q.subject}{q.topic ? ' · ' + q.topic : ''}</small>
          <RichText as="h3" text={say(q.prompt)} />
          {q.qtype === 'text' ? (
            <form className={'manswer' + (res ? (res.ok ? ' right' : ' wrong') : '')} onSubmit={(e) => { e.preventDefault(); send(answer.trim()); }}>
              <label>Javob<input value={answer} maxLength={200} required readOnly={!!res} autoComplete="off" onChange={(e) => setAnswer(e.target.value)} /></label>
              {!res && <button className="primary" disabled={busy || !answer.trim()}><Check size={17} /> Tekshirish</button>}
            </form>
          ) : (
            <div className="options">
              {q.options.map((o, j) => {
                const L = String.fromCharCode(65 + j);
                const mark = !res ? (answer === L ? ' chosen' : '') : L === res.answer ? ' isright' : L === answer ? ' iswrong' : '';
                return <button key={L} className={'option' + mark} aria-pressed={answer === L} disabled={busy || !!res} onClick={() => send(L)}><b>{L}</b><RichText text={say(o)} /></button>;
              })}
            </div>
          )}
          <div role="status">
            {res?.ok && <p className="msay ok"><b>To‘g‘ri!</b> Bu savol ro‘yxatdan tushdi.</p>}
            {res && !res.ok && <p className="msay bad"><b>To‘g‘ri javob:</b> <RichText text={say(res.answer)} />. Savol keyinroq yana chiqadi.</p>}
          </div>
          <div className="mlinks">
            {res && <button className="primary" onClick={() => next(q.id)}>Keyingi savol <ArrowRight size={17} /></button>}
            {res && !res.ok && q.topic && <button className="link" onClick={() => onLearn({ subject: q.subject, topic: q.topic })}><GraduationCap size={16} /> Mavzuni AI ustoz tushuntirsin</button>}
            {!res && d.left > 1 && <button className="link" onClick={() => next(q.id)}>Boshqa savol</button>}
          </div>
        </article>
      )}
    </div>
  );
}
