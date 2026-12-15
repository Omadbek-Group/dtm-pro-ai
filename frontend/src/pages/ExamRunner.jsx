import { RichText } from '../ui';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, Flag, Clock, Send, Cloud, CloudOff, PenLine } from 'lucide-react';
import { post, put } from '../api';

const pad = (n) => String(n).padStart(2, '0');
function fmtLeft(ms) {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${pad(Math.floor(s / 3600))}:${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}`;
}

export default function ExamRunner({ attempt, onFinish, onExit }) {
  const flat = useMemo(() => {
    const out = [];
    attempt.blocks.forEach((b, bi) => b.questions.forEach((q) => out.push({ ...q, block: bi, blockName: b.name, weight: b.weight })));
    return out;
  }, [attempt]);
  const isCefr = attempt.kind === 'cefr';
  const local = `attempt_${attempt.id}`;
  const stored = useMemo(() => {
    try { return JSON.parse(localStorage.getItem(local) || '{}'); } catch { return {}; }
  }, [local]);

  const [answers, setAnswers] = useState({ ...(attempt.answers || {}), ...(stored.answers || {}) });
  const [flags, setFlags] = useState(stored.flags || {});
  const [writing, setWriting] = useState(stored.writing || '');
  const [idx, setIdx] = useState(0);
  const [onWriting, setOnWriting] = useState(false);
  const [saveState, setSaveState] = useState('saved');
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const offset = useRef(new Date(attempt.server_now).getTime() - Date.now());
  const deadline = new Date(attempt.deadline).getTime();
  const [left, setLeft] = useState(deadline - (Date.now() + offset.current));
  const submitted = useRef(false);

  // localStorage zaxira
  useEffect(() => {
    localStorage.setItem(local, JSON.stringify({ answers, flags, writing }));
  }, [answers, flags, writing, local]);

  // serverga avtomatik saqlash
  const first = useRef(true);
  useEffect(() => {
    if (first.current) { first.current = false; return; }
    setSaveState('saving');
    const t = setTimeout(() => {
      put(`/attempts/${attempt.id}/answers`, { answers })
        .then(() => setSaveState('saved'))
        .catch(() => setSaveState('error'));
    }, 1200);
    return () => clearTimeout(t);
  }, [answers, attempt.id]);

  const submit = useCallback(async () => {
    if (submitted.current) return;
    submitted.current = true;
    setBusy(true);
    try {
      const r = await post(`/attempts/${attempt.id}/submit`, { answers, writing: isCefr ? writing : null });
      localStorage.removeItem(local);
      onFinish(r);
    } catch (e) {
      submitted.current = false;
      setErr(e.message);
      setBusy(false);
    }
  }, [answers, writing, attempt.id, isCefr, local, onFinish]);

  // taymer
  useEffect(() => {
    const t = setInterval(() => {
      const l = deadline - (Date.now() + offset.current);
      setLeft(l);
      if (l <= 0) submit();
    }, 1000);
    return () => clearInterval(t);
  }, [deadline, submit]);

  // sahifadan chiqib ketishdan ogohlantirish
  useEffect(() => {
    const h = (e) => { e.preventDefault(); e.returnValue = ''; };
    window.addEventListener('beforeunload', h);
    return () => window.removeEventListener('beforeunload', h);
  }, []);

  const q = flat[idx];
  const choose = (letter) => q && setAnswers((a) => ({ ...a, [q.id]: letter }));
  const go = (i) => { setOnWriting(false); setIdx(Math.max(0, Math.min(flat.length - 1, i))); };

  // klaviatura: A–D / 1–4 tanlash, ← → o‘tish
  useEffect(() => {
    const h = (e) => {
      if (onWriting || confirm || ['INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
      const k = e.key.toUpperCase();
      const n = q?.options.length || 4;
      if (/^[1-6]$/.test(k) && Number(k) <= n) choose(String.fromCharCode(64 + Number(k)));
      else if (/^[A-F]$/.test(k) && k.charCodeAt(0) - 64 <= n) choose(k);
      else if (e.key === 'ArrowRight') go(idx + 1);
      else if (e.key === 'ArrowLeft') go(idx - 1);
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  });

  const answered = flat.filter((x) => answers[x.id]).length;
  const unanswered = flat.length - answered;
  const words = writing.trim() ? writing.trim().split(/\s+/).length : 0;
  const danger = left < 5 * 60 * 1000;

  return (
    <div className="runner">
      <div className="runtop">
        <div>
          <span className="eyebrow">{attempt.mock_id ? 'REJALASHTIRILGAN MOCK' : 'AMALIY REJIM'}</span>
          <h2>{attempt.title}</h2>
          {attempt.variant_code && <small className="muted">Variant: {attempt.variant_code}</small>}
        </div>
        <div className="runmeta">
          <span className={'save ' + saveState}>
            {saveState === 'error' ? <CloudOff size={15} /> : <Cloud size={15} />}
            {saveState === 'saving' ? 'Saqlanmoqda…' : saveState === 'error' ? 'Saqlanmadi (internet?)' : 'Saqlandi'}
          </span>
          <span className={'timer ' + (danger ? 'danger' : '')}><Clock size={17} /> {fmtLeft(left)}</span>
          <button className="primary" onClick={() => setConfirm(true)} disabled={busy}><Send size={15} /> Yakunlash</button>
        </div>
      </div>

      <div className="blocktabs">
        {attempt.blocks.map((b, bi) => {
          const firstIdx = flat.findIndex((x) => x.block === bi);
          const cnt = b.questions.filter((x) => answers[x.id]).length;
          return (
            <button key={bi} className={!onWriting && q?.block === bi ? 'on' : ''} onClick={() => go(firstIdx)} disabled={firstIdx < 0}>
              {b.name} <small>{cnt}/{b.questions.length}</small>
            </button>
          );
        })}
        {isCefr && (
          <button className={onWriting ? 'on' : ''} onClick={() => setOnWriting(true)}>
            <PenLine size={13} /> Writing <small>{words} so‘z</small>
          </button>
        )}
      </div>

      <div className="runbody">
        <div className="qpanel">
          {onWriting ? (
            <div className="question big">
              <div className="qmeta"><span>WRITING</span><span>O‘qituvchi tekshiradi · yakuniy natijaning 25 %</span></div>
              <h3>{attempt.writing_prompt}</h3>
              <textarea rows={14} value={writing} onChange={(e) => setWriting(e.target.value)} placeholder="Write your answer here…" />
              <div className="formfoot"><small>{words} so‘z · {writing.length} belgi</small></div>
            </div>
          ) : q ? (
            <div className="question big">
              <div className="qmeta">
                <span>SAVOL {idx + 1} / {flat.length}</span>
                <span>{q.blockName}{q.weight !== 1 ? ` · ${String(q.weight).replace('.', ',')} ball` : ''}{q.level ? ` · ${q.level}` : ''}</span>
              </div>
              <RichText as="h3" text={q.prompt} />
              <div className="options">
                {q.options.map((opt, j) => {
                  const letter = String.fromCharCode(65 + j);
                  return (
                    <button key={letter} className={'option ' + (answers[q.id] === letter ? 'chosen' : '')} onClick={() => choose(letter)}>
                      <b>{letter}</b><RichText text={opt} />
                    </button>
                  );
                })}
              </div>
              <div className="qnav">
                <button className="ghost" onClick={() => go(idx - 1)} disabled={idx === 0}><ChevronLeft size={16} /> Oldingi</button>
                <button className={'ghost ' + (flags[q.id] ? 'flagged' : '')} onClick={() => setFlags((f) => ({ ...f, [q.id]: !f[q.id] }))}>
                  <Flag size={15} /> {flags[q.id] ? 'Belgilangan' : 'Keyinroq qaytish'}
                </button>
                {idx < flat.length - 1 ? (
                  <button className="primary" onClick={() => go(idx + 1)}>Keyingi <ChevronRight size={16} /></button>
                ) : isCefr ? (
                  <button className="primary" onClick={() => setOnWriting(true)}>Writing’ga o‘tish <ChevronRight size={16} /></button>
                ) : (
                  <button className="primary" onClick={() => setConfirm(true)}>Yakunlash <Send size={15} /></button>
                )}
              </div>
              <p className="hint">Klaviatura: A–D yoki 1–4 — javob tanlash, ← → — savollar orasida o‘tish.</p>
            </div>
          ) : (
            <p className="muted">Savollar topilmadi.</p>
          )}
        </div>

        <aside className="qgridpanel">
          <div className="progress">
            <b>{answered}</b> / {flat.length} javob berildi
            <div className="bar"><i className="good" style={{ width: (answered / Math.max(1, flat.length)) * 100 + '%' }} /></div>
          </div>
          {attempt.blocks.map((b, bi) => (
            <div key={bi} className="gridblock">
              <small>{b.name}</small>
              <div className="qgrid">
                {flat.map((x, i) => x.block === bi && (
                  <button key={x.id} onClick={() => go(i)}
                    className={[answers[x.id] && 'done', flags[x.id] && 'flag', !onWriting && i === idx && 'cur'].filter(Boolean).join(' ')}>
                    {i + 1}
                  </button>
                ))}
              </div>
            </div>
          ))}
          <div className="legend"><span><i className="done" /> javob</span><span><i className="flag" /> belgilangan</span><span><i /> bo‘sh</span></div>
          <button className="ghost wide" onClick={onExit}>Keyinroq davom ettirish</button>
        </aside>
      </div>

      {confirm && (
        <div className="modalbg">
          <div className="modal">
            <h2>Imtihonni yakunlaysizmi?</h2>
            <p>{answered} ta savolga javob berdingiz.{unanswered > 0 && <> <b className="warn">{unanswered} ta savol javobsiz qoldi.</b></>}</p>
            {isCefr && !words && <p className="warn">Writing qismi bo‘sh — u 0 ball deb hisoblanadi.</p>}
            {attempt.mock_id && <p className="muted">Bu rejalashtirilgan mock — yakunlagandan keyin qayta topshirib bo‘lmaydi. Natija e’lon qilingan kuni ochiladi.</p>}
            {err && <p className="error">{err}</p>}
            <div className="modalbtns">
              <button className="ghost" onClick={() => setConfirm(false)}>Davom etish</button>
              <button className="primary" onClick={submit} disabled={busy}>{busy ? 'Yuborilmoqda…' : 'Ha, yakunlash'}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
