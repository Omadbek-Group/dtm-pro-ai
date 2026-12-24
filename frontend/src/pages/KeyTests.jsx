import React, { useState } from 'react';
import { FileText, Paperclip, Pencil, Send, Trash2, X } from 'lucide-react';
import { API, call, del, post, put } from '../api';
import { Badge, Empty, Table, fmtDate } from '../ui';
import { readFile } from './English';
import { useLoad } from './Student';

const pretty = (key) => [...key].map((a, i) => `${i + 1}${a}`).join(' ');
const isImage = (f) => /\.(png|jpg|gif|webp)$/.test(f);

/* Ustoz: savollar fayli va javoblar kaliti; o‘quvchilar kod bilan botda topshiradi */
export function KeyTestsAdmin({ notify }) {
  const [d, reload] = useLoad(() => call('/teacher/keytests'));
  const empty = { title: '', key: '' };
  const [f, setF] = useState(empty);
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(null);      // natijalari ochilgan test
  const [edit, setEdit] = useState(null);
  const run = async (fn) => { try { const r = await fn(); if (r?.message) notify(r.message); reload(); return r || true; } catch (e) { notify(e.message, true); return null; } };
  const addFiles = (list) => {
    const ok = [...list].filter((x) => x.size <= 8 * 1024 * 1024);
    if (ok.length < list.length) notify('8 MB dan katta fayl qo‘shilmadi', true);
    setFiles((cur) => [...cur, ...ok].slice(0, 5));
  };
  const create = async (e) => {
    e.preventDefault();
    setBusy(true);
    const ok = await run(async () => post('/teacher/keytests', { ...f, files: await Promise.all(files.map(async (x) => ({ filename: x.name, data: await readFile(x) }))) }));
    if (ok) { setF(empty); setFiles([]); }
    setBusy(false);
  };
  const saveEdit = async (e) => { e.preventDefault(); if (await run(() => put('/teacher/keytests/' + edit.code, edit))) { setEdit(null); setOpen(null); } };
  const link = async () => {
    try { window.open((await post('/me/telegram/link', {})).url, '_blank', 'noopener'); notify('Telegram’da «Start» bosing, so‘ng sahifani yangilang.'); } catch (e) { notify(e.message, true); }
  };
  if (!d) return <p className="muted">Yuklanmoqda…</p>;
  return (
    <>
      <form className="form panel" onSubmit={create}>
        <h3>Yangi kalitli test</h3>
        <p className="muted">Savollarni rasm, PDF yoki Word qilib yuklang va javoblar kalitini yozing. O‘quvchi test kodi bilan javobini Telegram botda yuboradi, natija darhol chiqadi. Savollar qog‘ozda bo‘lsa, fayl shart emas.</p>
        <label>Test nomi<input required minLength={2} maxLength={120} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="Masalan: Kimyo, 5-mavzu" /></label>
        <label>Javoblar kaliti<textarea required rows={3} value={f.key} onChange={(e) => setF({ ...f, key: e.target.value })} placeholder="1a2b3c4d yoki abcd" /></label>
        <div className="dropzone small" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}>
          <Paperclip size={16} />
          <span>Savollar faylini shu yerga tashlang yoki</span>
          <label className="ghost sm">tanlang<input type="file" multiple hidden accept=".pdf,.doc,.docx,image/png,image/jpeg,image/webp" onChange={(e) => { addFiles(e.target.files); e.target.value = ''; }} /></label>
          <small className="muted">Rasm, PDF yoki Word, 5 tagacha, har biri 8 MB gacha</small>
        </div>
        {files.length > 0 && <div className="filechips">{files.map((x, i) => <span key={i}>{x.name}<button type="button" aria-label={`${x.name} faylini olib tashlash`} onClick={() => setFiles(files.filter((_, j) => j !== i))}><X size={12} /></button></span>)}</div>}
        <div className="formfoot"><small>Javob variantlari: A dan F gacha.</small><button className="primary" disabled={busy}>{busy ? 'Yuklanmoqda…' : 'Test yaratish'}</button></div>
      </form>
      {d.bot && (
        <div className="info slim block">
          {d.linked
            ? <>Bot akkauntingizga ulangan{d.tg_username && <> (<b>@{d.tg_username}</b>)</>}. Testni to‘g‘ridan-to‘g‘ri <b>@{d.bot}</b> botiga ham yuborishingiz mumkin: savollar rasmi yoki fayli, izohiga birinchi qatorda test nomi, ikkinchi qatorda kalit.</>
            : <>Testni Telegram’dan ham yaratish uchun <b>@{d.bot}</b> botini akkauntingizga ulang.</>}
          <div><button type="button" className="ghost sm" onClick={link}><Send size={14} /> {d.linked ? 'Boshqa Telegram’ni ulash' : 'Telegram’ni ulash'}</button></div>
        </div>
      )}
      <div className="panel">
        <h3>Testlar</h3>
        {!d.tests.length && <Empty>Hali kalitli test yo‘q. Yuqorida birinchisini yarating.</Empty>}
        {d.tests.map((t) => (
          <div className="keytest" key={t.code}>
            <div className="keyhead">
              <b className="keycode">{t.code}</b>
              <div>
                <b>{t.title}</b> {t.closed && <Badge color="gray">Yopilgan</Badge>}
                <p className="muted small">{t.key.length} ta savol, {t.n} ta javob. {fmtDate(t.created_at)}{t.owner && `, ${t.owner}`}</p>
              </div>
              <div className="qactions">
                <button className="ghost sm" onClick={() => setOpen(open === t.code ? null : t.code)}>{open === t.code ? 'Yopish' : 'Natijalar'}</button>
                <button className="iconbtn" title="Nomi va kalitini tahrirlash" onClick={() => setEdit({ code: t.code, title: t.title, key: pretty(t.key), closed: t.closed })}><Pencil size={15} /></button>
                <button className="iconbtn" title="O‘chirish" onClick={() => window.confirm(`«${t.title}» va uning ${t.n} ta natijasi o‘chirilsinmi?`) && run(() => del('/teacher/keytests/' + t.code))}><Trash2 size={15} /></button>
              </div>
            </div>
            {edit?.code === t.code && (
              <form className="form" onSubmit={saveEdit}>
                <label>Test nomi<input required minLength={2} maxLength={120} value={edit.title} onChange={(e) => setEdit({ ...edit, title: e.target.value })} /></label>
                <label>Javoblar kaliti<textarea required rows={3} value={edit.key} onChange={(e) => setEdit({ ...edit, key: e.target.value })} /></label>
                <label className="check"><input type="checkbox" checked={edit.closed} onChange={(e) => setEdit({ ...edit, closed: e.target.checked })} /> Testni yopish (javob qabul qilinmaydi, topshirganlarga to‘g‘ri javoblar ko‘rinadi)</label>
                <div className="formfoot"><button type="button" className="ghost" onClick={() => setEdit(null)}>Bekor qilish</button><button className="primary">Saqlash</button></div>
              </form>
            )}
            {open === t.code && <><Files files={t.files} /><p className="muted small">Kalit: {pretty(t.key)}</p><Results code={t.code} /></>}
          </div>
        ))}
      </div>
    </>
  );
}

function Results({ code }) {
  const [rows] = useLoad(() => call('/teacher/keytests/' + code));
  if (!rows) return <p className="muted">Yuklanmoqda…</p>;
  if (!rows.length) return <Empty>Hali hech kim javob yubormagan.</Empty>;
  return (
    <div className="tablewrap"><Table>
      <thead><tr><th>O‘quvchi</th><th>Guruh</th><th>Natija</th><th>Xato savollar</th><th>Yuborgan vaqti</th></tr></thead>
      <tbody>{rows.map((r, i) => (
        <tr key={r.user_id}><td>{i + 1}. <b>{r.name}</b></td><td>{r.group_name || '—'}</td><td><b>{r.correct}/{r.total}</b> ({r.percent}%)</td>
          <td>{r.wrong.join(', ') || '—'}{r.empty.length > 0 && <small className="muted"> javobsiz: {r.empty.join(', ')}</small>}</td><td>{fmtDate(r.created_at)}</td></tr>
      ))}</tbody>
    </Table></div>
  );
}

function Files({ files }) {
  return files.map((f) => (isImage(f)
    ? <a key={f} href={`${API}/media/${f}`} target="_blank" rel="noreferrer"><img className="keyimg" src={`${API}/media/${f}`} alt="Test savollari" /></a>
    : <a key={f} className="ghost sm btnlink" href={`${API}/media/${f}`} target="_blank" rel="noreferrer"><FileText size={15} /> Savollarni ochish ({f.endsWith('.pdf') ? 'PDF' : 'Word'})</a>));
}
