import { RichText } from '../ui';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, Flag, Clock, Send, Cloud, CloudOff, PenLine } from 'lucide-react';
import { post, put } from '../api';
import { ListenPlayer, ReadingText } from './English';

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
  const tasks = attempt.writing_tasks?.length ? attempt.writing_tasks
    : isCefr ? [{ key: 'w1', title: 'Writing', prompt: attempt.writing_prompt, min_words: 150 }] : [];
  const hasWriting = tasks.length > 0;
  const passages = attempt.passages || {};
  const local = `attempt_${attempt.id}`;
  const stored = useMemo(() => {
    try { return JSON.parse(localStorage.getItem(local) || '{}'); } catch { return {}; }
  }, [local]);

  const [answers, setAnswers] = useState({ ...(attempt.answers || {}), ...(stored.answers || {}) });
  const [flags, setFlags] = useState(stored.flags || {});
  const [writings, setWritings] = useState(stored.writings || (stored.writing ? { w1: stored.writing } : {}));
  const [idx, setIdx] = useState(0);
  const [onWriting, setOnWriting] = useState(false);   // false yoki topshiriq kaliti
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
    localStorage.setItem(local, JSON.stringify({ answers, flags, writings }));
  }, [answers, flags, writings, local]);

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
      const r = await post(`/attempts/${attempt.id}/submit`, hasWriting ? { answers, writings, writing: writings[tasks[0].key] || null } : { answers });
      localStorage.removeItem(local);
      onFinish(r);
    } catch (e) {
      submitted.current = false;
      setErr(e.message);
      setBusy(false);
    }
  }, [answers, writings, attempt.id, hasWriting, local, onFinish]); // eslint-disable-line react-hooks/exhaustive-deps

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
      if (q?.qtype === 'text') return;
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
  const wc = (t) => (t && t.trim() ? t.trim().split(/\s+/).length : 0);
  const task = tasks.find((t) => t.key === onWriting);
  const passage = q?.passage_id ? passages[q.passage_id] : null;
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
        {tasks.map((t) => (
          <button key={t.key} className={onWriting === t.key ? 'on' : ''} onClick={() => setOnWriting(t.key)}>
            <PenLine size={13} /> {t.title} <small>{wc(writings[t.key])} so‘z</small>
          </button>
        ))}
      </div>

      <div className="runbody">
        <div className="qpanel">
          {task ? (
            <div className="question big">
              <div className="qmeta">
                <span>{task.title.toUpperCase()}</span>
                <span>{task.minutes ? `Tavsiya: ${task.minutes} daqiqa · ` : ''}kamida {task.min_words} so‘z · avtomatik taxmin + o‘qituvchi bahosi</span>
              </div>
              <RichText as="div" className="taskprompt" text={task.prompt} />
              <textarea rows={16} value={writings[task.key] || ''} onChange={(e) => setWritings((w) => ({ ...w, [task.key]: e.target.value }))} placeholder="Write your answer here…" spellCheck={false} />
              <div className="formfoot">
                <small className={wc(writings[task.key]) < task.min_words ? 'warn' : ''}>{wc(writings[task.key])} / {task.min_words} so‘z</small>
                {tasks.indexOf(task) < tasks.length - 1
                  ? <button className="primary" onClick={() => setOnWriting(tasks[tasks.indexOf(task) + 1].key)}>Keyingi topshiriq <ChevronRight size={16} /></button>
                  : <button className="primary" onClick={() => setConfirm(true)}>Yakunlash <Send size={15} /></button>}
              </div>
            </div>
          ) : q ? (
            <div className={'question big' + (passage?.section === 'reading' ? ' withpassage' : '')}>
              {passage?.section === 'reading' && <ReadingText passage={passage} />}
              {passage?.section === 'listening' && <ListenPlayer passage={passage} storeKey={attempt.id} />}
              <div className="qside">
              <div className="qmeta">
                <span>SAVOL {idx + 1} / {flat.length}</span>
                <span>{q.blockName}{q.weight !== 1 ? ` · ${String(q.weight).replace('.', ',')} ball` : ''}{q.level ? ` · ${q.level}` : ''}</span>
              </div>
              <RichText as="h3" text={q.prompt} />
              {q.qtype === 'text' ? (
                <input className="gapinput" value={answers[q.id] || ''} maxLength={120} placeholder="Javobni yozing…"
                  onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))} />
              ) : <div className="options">
                {q.options.map((opt, j) => {
                  const letter = String.fromCharCode(65 + j);
                  return (
                    <button key={letter} className={'option ' + (answers[q.id] === letter ? 'chosen' : '')} onClick={() => choose(letter)}>
                      <b>{letter}</b><RichText text={opt} />
                    </button>
                  );
                })}
              </div>}
              <div className="qnav">
                <button className="ghost" onClick={() => go(idx - 1)} disabled={idx === 0}><ChevronLeft size={16} /> Oldingi</button>
                <button className={'ghost ' + (flags[q.id] ? 'flagged' : '')} onClick={() => setFlags((f) => ({ ...f, [q.id]: !f[q.id] }))}>
                  <Flag size={15} /> {flags[q.id] ? 'Belgilangan' : 'Keyinroq qaytish'}
                </button>
                {idx < flat.length - 1 ? (
                  <button className="primary" onClick={() => go(idx + 1)}>Keyingi <ChevronRight size={16} /></button>
                ) : hasWriting ? (
                  <button className="primary" onClick={() => setOnWriting(tasks[0].key)}>Writing’ga o‘tish <ChevronRight size={16} /></button>
                ) : (
                  <button className="primary" onClick={() => setConfirm(true)}>Yakunlash <Send size={15} /></button>
                )}
              </div>
              <p className="hint">Klaviatura: A–D yoki 1–4 — javob tanlash, ← → — savollar orasida o‘tish.</p>
              </div>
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
            {tasks.filter((t) => !wc(writings[t.key])).map((t) => <p key={t.key} className="warn">{t.title} bo‘sh — u 0 ball deb hisoblanadi.</p>)}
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
