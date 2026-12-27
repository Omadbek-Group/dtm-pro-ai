import React, { useState } from 'react';
import { ArrowUpRight, MessageSquareText } from 'lucide-react';
import { call, post, put } from '../api';
import { Badge, Empty, fmtDate } from '../ui';
import { useLoad } from './Student';

const TUR = { xato: ['Xato', 'red'], taklif: ['Taklif', 'indigo'] };
const ROL = { student: 'o‘quvchi', teacher: 'o‘qituvchi' };

function Xabar({ r, dev, onDone }) {
  return (
    <article className="taklif">
      <p className="chips"><Badge color={TUR[r.kind][1]}>{TUR[r.kind][0]}</Badge>{r.done ? <Badge color="green">Hal qilindi</Badge> : <Badge color="amber">{dev ? 'Yangi' : 'Ko‘rib chiqilmoqda'}</Badge>}<small>{fmtDate(r.created_at)}</small></p>
      <p className="taklifmatn" translate="no">{r.text}</p>
      {dev && <div><small className="muted"><span translate="no">{r.name}</span>, {ROL[r.role]}{r.center && <>, <span translate="no">{r.center}</span></>}</small><button className="ghost sm" onClick={() => onDone(r)}>{r.done ? 'Qayta ochish' : 'Hal qilindi'}</button></div>}
    </article>
  );
}

/* Hammada: yuborish va o‘zinikining holati. Dasturchida: kelgan hamma xabarlar */
export function TaklifPage({ user, notify }) {
  const [rows, reload] = useLoad(() => call('/feedback'));
  const [kind, setKind] = useState('xato');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const send = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { notify((await post('/feedback', { kind, text })).message); setText(''); reload(); } catch (er) { notify(er.message, true); }
    setBusy(false);
  };
  const done = async (r) => { try { await put('/feedback/' + r.id, { done: !r.done }); reload(); } catch (er) { notify(er.message, true); } };
  return (
    <>
      {!user.is_dev && (
        <form className="panel form" onSubmit={send}>
          <h3>Dasturchiga yozing</h3>
          <div className="seg" role="group" aria-label="Xabar turi">
            {[['xato', 'Xato topdim'], ['taklif', 'Taklifim bor']].map(([k, l]) => <button type="button" key={k} className={k === kind ? 'on' : ''} aria-pressed={k === kind} onClick={() => setKind(k)}>{l}</button>)}
          </div>
          <label>{kind === 'xato' ? 'Qayerda va nima noto‘g‘ri ishladi?' : 'Nimani qo‘shish yoki yaxshilash kerak?'}
            <textarea rows={5} required minLength={5} maxLength={1000} value={text} onChange={(e) => setText(e.target.value)}
              placeholder={kind === 'xato' ? 'Masalan: Kimyo testining 5-savolida ikkita to‘g‘ri javob bor' : 'Masalan: Geografiyadan xarita bilan ishlash mashqi bo‘lsin'} />
          </label>
          <button className="primary" disabled={busy}>{busy ? 'Yuborilmoqda…' : 'Yuborish'}</button>
        </form>
      )}
      <div className="panel">
        <h3>{user.is_dev ? 'Kelgan xabarlar' : 'Yuborgan xabarlarim'}</h3>
        {!rows ? <p className="muted">Yuklanmoqda…</p> : rows.length ? rows.map((r) => <Xabar key={r.id} r={r} dev={user.is_dev} onDone={done} />)
          : <Empty>{user.is_dev ? 'Hali xabar yo‘q. O‘quvchi yoki o‘qituvchi yozsa, shu yerda ko‘rinadi.' : 'Hali hech narsa yubormagansiz.'}</Empty>}
      </div>
    </>
  );
}

/* Dasturchi bosh sahifasida: hal bo‘lmagan xabarlar ko‘rinib turadi */
export function TaklifBlock({ nav }) {
  const [rows] = useLoad(() => call('/feedback').catch(() => []));
  const open = (rows || []).filter((r) => !r.done);
  if (!open.length) return null;
  return (
    <button className="quizrow" onClick={() => nav('fikr')}><MessageSquareText size={20} /><span><b>Yangi taklif va xatolar: {open.length} ta</b><span translate="no">{open[0].text.slice(0, 90)}</span></span><ArrowUpRight size={18} /></button>
  );
}
