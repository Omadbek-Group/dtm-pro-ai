import React, { useState } from 'react';
import { Copy, FileUp, Info, Database, Sparkles, Trash2, X } from 'lucide-react';
import { del, post } from '../api';
import { Badge, RichText } from '../ui';
import { readFile, shrinkPhoto } from './English';

const COUNTS = [10, 20, 30];
const TAG = { ai: ['amber', 'AI taklifi, tekshiring'], file: ['green', 'Fayldan olindi'], bank: ['green', 'Bazadan'], ustoz: ['green', 'Siz tanladingiz'], '': ['red', 'Javobni tanlang'] };

/* Ustoz uchun tez test: fayl, rasm, matn yoki bazadan. Javobi yo‘q savolga AI taklif beradi, test faqat tasdiqdan keyin ochiladi */
export function TezTest({ info, bot, notify, onChange }) {
  const [from, setFrom] = useState('file');
  const [count, setCount] = useState(10);
  const [title, setTitle] = useState('');
  const [text, setText] = useState('');
  const [topic, setTopic] = useState('');
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState(null);
  const [ready, setReady] = useState(null);      // yaratilgan test: kodi va nomi
  const add = (list) => {
    const ok = [...list].filter((x) => x.type.startsWith('image/') || x.size <= 8 * 1024 * 1024);
    if (ok.length < list.length) notify('8 MB dan katta fayl qo‘shilmadi', true);
    setFiles((cur) => [...cur, ...ok].slice(0, 5));
  };
  const make = async (e) => {
    e.preventDefault();
    setBusy(true);
    setReady(null);
    try {
      const d = from === 'bank'
        ? await post('/teacher/drafts/bank', { topic, count })
        : await post('/teacher/drafts', { title, text, count: count || info.most, files: await Promise.all(files.map(async (f) => (f.type.startsWith('image/') ? shrinkPhoto(f, 2200) : { filename: f.name, data: await readFile(f) }))) });
      setDraft(d);
      setFiles([]);
      setText('');
      setTitle('');
      onChange();
    } catch (er) { notify(er.message, true); }
    setBusy(false);
  };
  const close = () => { setDraft(null); onChange(); };
  if (draft) return <Tekshiruv key={draft.id} draft={draft} notify={notify} onClose={close} onReady={(r) => { setReady(r); close(); }} />;
  return (
    <>
      {ready && <Tayyor {...ready} bot={bot} notify={notify} onClose={() => setReady(null)} />}
      <form className="form panel tez" onSubmit={make}>
        <h3>Bir daqiqada test</h3>
        <p className="muted">Savollar faylini{info.ocr ? ' yoki rasmini' : ''} yuklang. Sayt savollarni o‘zi o‘qiydi, javobi yo‘q bo‘lsa {info.ai ? 'AI taklif qiladi' : 'siz belgilaysiz'}, siz tasdiqlaysiz. Test botda kod bilan ishlaydi.</p>
        <div className="partpick">
          <button type="button" className={from === 'file' ? 'on' : ''} onClick={() => setFrom('file')}><span><FileUp size={15} /> {info.ocr ? 'Fayl, rasm yoki matn' : 'Fayl yoki matn'}</span></button>
          {info.subject && <button type="button" className={from === 'bank' ? 'on' : ''} onClick={() => setFrom('bank')}><span><Database size={15} /> Bazadan tayyor savollar</span></button>}
        </div>
        {from === 'file' ? (
          <>
            <div className="dropzone small" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); add(e.dataTransfer.files); }}>
              <FileUp size={18} />
              <span>Faylni shu yerga tashlang yoki</span>
              <label className="primary sm">tanlang<input type="file" multiple hidden accept={'.pdf,.docx,.txt' + (info.ocr ? ',image/png,image/jpeg,image/webp' : '')} onChange={(e) => { add(e.target.files); e.target.value = ''; }} /></label>
              <small className="muted">{info.ocr ? 'Word, PDF, TXT yoki rasm' : 'Word, PDF yoki TXT'}, 5 tagacha</small>
            </div>
            {files.length > 0 && <div className="filechips">{files.map((x, i) => <span key={i}>{x.name}<button type="button" aria-label={`${x.name} faylini olib tashlash`} onClick={() => setFiles(files.filter((_, j) => j !== i))}><X size={12} /></button></span>)}</div>}
            <label>Yoki savollarni shu yerga qo‘ying<textarea rows={3} maxLength={50000} value={text} onChange={(e) => setText(e.target.value)} placeholder={'1. Savol matni\nA) … B) … C) … D) …'} /></label>
            <label>Test nomi (ixtiyoriy)<input maxLength={120} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Masalan: Kimyo, 5-mavzu" /></label>
          </>
        ) : (
          <label>Mavzu<select value={topic} onChange={(e) => setTopic(e.target.value)}><option value="">{info.subject}: hamma mavzulardan</option>{info.topics.map((t) => <option key={t}>{t}</option>)}</select></label>
        )}
        <div className="tezcount" role="group" aria-label="Savollar soni">
          <b>Savollar soni</b>
          <div className="partpick">
            {COUNTS.map((n) => <button type="button" key={n} aria-pressed={count === n} className={count === n ? 'on' : ''} onClick={() => setCount(n)}>{n} ta</button>)}
            {from === 'file' && <button type="button" aria-pressed={count === 0} className={count === 0 ? 'on' : ''} onClick={() => setCount(0)}>Fayldagi hammasi</button>}
          </div>
        </div>
        <div className="formfoot"><small>{busy && from === 'file' ? 'Savollar o‘qilyapti va javoblar aniqlanyapti. Bir daqiqagacha kuting.' : 'Test hali yaratilmaydi, avval siz tekshirasiz.'}</small>
          <button className="primary" disabled={busy || (from === 'file' ? !files.length && !text.trim() : count === 0)}>{busy ? 'Tayyorlanmoqda…' : 'Tayyorlash'}</button></div>
      </form>
      {info.drafts.length > 0 && (
        <div className="panel">
          <h3>Tasdiqlanmagan testlar</h3>
          {info.drafts.map((d) => (
            <div className="keytest keyhead" key={d.id}>
              <b className="keycode">{d.questions.length}</b>
              <div><b>{d.title}</b><p className="muted small">{gaps(d.questions) ? `${gaps(d.questions)} ta savolning javobi yo‘q` : 'Tekshirib, tasdiqlash qoldi'}</p></div>
              <div className="qactions"><button className="primary sm" onClick={() => setDraft(d)}>Tekshirish</button></div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}

const gaps = (qs) => qs.filter((q) => !q.answer).length;

/* Savollarni tekshirish: javobni tanlash, noto‘g‘ri o‘qilgan matnni tuzatish, keraksiz savolni olib tashlash */
function Tekshiruv({ draft, notify, onClose, onReady }) {
  const [title, setTitle] = useState(draft.title);
  const [qs, setQs] = useState(draft.questions);
  const [busy, setBusy] = useState(false);
  const edit = (i, patch) => setQs((cur) => cur.map((q, j) => (j === i ? { ...q, ...patch } : q)));
  const left = gaps(qs);
  const ai = qs.filter((q) => q.by === 'ai').length;
  const confirm = async () => {
    setBusy(true);
    try {
      const r = await post(`/teacher/drafts/${draft.id}/confirm`, { title, questions: qs.map(({ prompt, options, answer }) => ({ prompt, options, answer })) });
      notify(r.message);
      onReady({ code: r.code, title, total: qs.length });
    } catch (e) { notify(e.message, true); setBusy(false); }
  };
  const drop = async () => {
    if (!window.confirm('Bu qoralama o‘chirilsinmi?')) return;
    try { await del('/teacher/drafts/' + draft.id); onClose(); } catch (e) { notify(e.message, true); }
  };
  return (
    <div className="panel form tekshiruv">
      <h3>Javoblarni tekshiring</h3>
      {ai > 0 && <div className="tekinfo"><Sparkles size={18} /><div>{ai} ta javobni AI taklif qildi. U xato qilishi mumkin, sariq belgili savollarga qarab chiqing.</div></div>}
      {draft.note && <div className="tekinfo"><Info size={18} /><div>{draft.note}.</div></div>}
      {draft.bad?.length > 0 && <p className="muted">O‘qilmay qolgan savollar: {draft.bad.join(', ')}. Ularni faylda to‘g‘rilab, qayta yuklashingiz mumkin.</p>}
      <label>Test nomi<input required minLength={2} maxLength={120} value={title} onChange={(e) => setTitle(e.target.value)} /></label>
      <ol className="tekshir">
        {qs.map((q, i) => { const [tone, tag] = TAG[q.by] || TAG['']; return (
          <li key={i} className={q.answer ? '' : 'gap'}>
            <div className="tekhead"><b>{i + 1}</b><Badge color={q.answer ? tone : 'red'}>{q.answer ? tag : 'Javobni tanlang'}</Badge>
              <button type="button" className="iconbtn" aria-label={`${i + 1}-savolni olib tashlash`} onClick={() => setQs(qs.filter((_, j) => j !== i))} disabled={qs.length < 2}><X size={15} /></button></div>
            {q.prompt.includes('[[img:') && <RichText as="div" text={q.prompt} />}
            <textarea aria-label={`${i + 1}-savol matni`} rows={q.prompt.split('\n').reduce((n, l) => n + Math.max(1, Math.ceil(l.length / (window.innerWidth < 640 ? 30 : 75))), 0)} value={q.prompt} onChange={(e) => edit(i, { prompt: e.target.value })} />
            {q.options.map((o, k) => { const a = String.fromCharCode(65 + k); return (
              <div className={'tekopt' + (q.answer === a ? ' on' : '')} key={a}>
                <button type="button" aria-pressed={q.answer === a} aria-label={`${i + 1}-savol, to‘g‘ri javob ${a}`} onClick={() => edit(i, { answer: a, by: 'ustoz', why: '' })}>{a}</button>
                {o.includes('[[img:') ? <RichText as="div" text={o} /> : <input aria-label={`${a} varianti`} value={o} onChange={(e) => edit(i, { options: q.options.map((x, m) => (m === k ? e.target.value : x)) })} />}
              </div>
            ); })}
            {q.why && <p className="muted small">AI izohi: {q.why}</p>}
          </li>
        ); })}
      </ol>
      <div className="formfoot tekfoot">
        <small>{left ? `${left} ta savolning javobini tanlang` : `${qs.length} ta savol tayyor`}</small>
        <div><button type="button" className="iconbtn" aria-label="Qoralamani o‘chirish" title="O‘chirish" onClick={drop}><Trash2 size={16} /></button><button type="button" className="ghost" onClick={onClose}>Keyinroq</button>
          <button type="button" className="primary" disabled={busy || left > 0 || title.trim().length < 2} onClick={confirm}>{busy ? 'Yaratilmoqda…' : 'Tasdiqlash'}</button></div>
      </div>
    </div>
  );
}

function Tayyor({ code, title, total, bot, notify, onClose }) {
  const link = bot && `https://t.me/${bot}?start=t_${code}`;
  const text = `📝 ${title}\nTest kodi: ${code}, ${total} ta savol${link ? `\n${link}` : ''}`;
  const copy = async () => { try { await navigator.clipboard.writeText(text); notify('Nusxa olindi. O‘quvchilarga yuboring.'); } catch { notify('Nusxa olinmadi, kodni qo‘lda yozing: ' + code, true); } };
  return (
    <div className="panel tayyor">
      <div><small>Test tayyor. O‘quvchi kodni botga yozadi:</small><b className="keycode">{code}</b><span>{title}, {total} ta savol</span></div>
      <div className="qactions"><button className="primary" onClick={copy}><Copy size={16} /> Xabarni nusxalash</button><button className="iconbtn" aria-label="Yopish" onClick={onClose}><X size={16} /></button></div>
    </div>
  );
}
