import React, { useState } from 'react';
import { FileText, Paperclip, Pencil, Send, Trash2, X } from 'lucide-react';
import { API, call, del, post, put } from '../api';
import { Badge, Empty, Table, fmtDate } from '../ui';
import { readFile, textFile } from './English';
import { useLoad } from './Student';
import { som } from './Wallet';
import { TezTest } from './Qoralama';
import { Skaner, VaraqaYukla } from './Skaner';

const pretty = (key) => [...key].map((a, i) => `${i + 1}${a}`).join(' ');
const isImage = (f) => /\.(png|jpg|gif|webp)$/.test(f);

/* Javoblar kaliti: qo‘lda yoziladi yoki Word, PDF, TXT fayldan o‘qiladi */
export function KeyField({ value, onChange, notify, required = false }) {
  const load = async (e) => {
    const file = e.target.files[0];
    e.target.value = '';
    if (!file) return;
    if (file.size > 8 * 1024 * 1024) { notify('Fayl juda katta (maksimum 8 MB)', true); return; }
    try {
      const r = await post('/teacher/key/read', { filename: file.name, data: await readFile(file) });
      onChange(r.text);
      notify(`${Object.keys(r.answers).length} ta javob o‘qildi. Tekshirib oling.`);
    } catch (er) { notify(er.message, true); }
  };
  return (
    <>
      <label>Javoblar kaliti<textarea required={required} rows={3} value={value} onChange={(e) => onChange(e.target.value)} placeholder="1a2b3c4d yoki abcd" /></label>
      <p className="keyfile"><label className="ghost sm">Kalitni fayldan o‘qish<input type="file" hidden accept=".docx,.pdf,.txt" onChange={load} /></label>
        <small className="muted">Word, PDF yoki TXT. Kalit surat bo‘lsa, harflarini qo‘lda yozing.</small></p>
    </>
  );
}

/* Ustoz: savollar fayli va javoblar kaliti; o‘quvchilar kod bilan botda topshiradi */
export function KeyTestsAdmin({ notify }) {
  const [d, reload] = useLoad(() => call('/teacher/keytests'));
  const [info, reloadInfo] = useLoad(() => call('/teacher/drafts'));
  const empty = { title: '', key: '', text: '' };
  const [f, setF] = useState(empty);
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [paper, setPaper] = useState(null);      // qog‘oz varaqasi so‘ralgan test
  const [saved, setSaved] = useState(0);      // skanerdan natija tushsa jadval yangilanadi
  const [copy, setCopy] = useState(null);      // tayyor testdan olingan qoralama
  const [open, setOpen] = useState(null);      // natijalari ochilgan test
  const [edit, setEdit] = useState(null);
  const run = async (fn) => { try { const r = await fn(); if (r?.message) notify(r.message); reload(); return r || true; } catch (e) { notify(e.message, true); return null; } };
  const addFiles = (list) => {
    const ok = [...list].filter((x) => x.size <= 8 * 1024 * 1024);
    if (ok.length < list.length) notify('8 MB dan katta fayl qo‘shilmadi', true);
    setFiles((cur) => [...cur, ...ok].slice(0, 4));      // beshinchisi — yozma savollar
  };
  const create = async (e) => {
    e.preventDefault();
    setBusy(true);
    const ok = await run(async () => post('/teacher/keytests', { ...f, files: await Promise.all((f.text.trim() ? [textFile(f.text, 'savollar.txt'), ...files] : files).map(async (x) => ({ filename: x.name, data: await readFile(x) }))) }));
    if (ok) { setF(empty); setFiles([]); }
    setBusy(false);
  };
  const saveEdit = async (e) => { e.preventDefault(); if (await run(() => put('/teacher/keytests/' + edit.code, { ...edit, price: Number(edit.price) }))) { setEdit(null); setOpen(null); } };
  const link = async () => {
    try { window.open((await post('/me/telegram/link', {})).url, '_blank', 'noopener'); notify('Telegram’da «Start» bosing, so‘ng sahifani yangilang.'); } catch (e) { notify(e.message, true); }
  };
  if (!d || !info) return <p className="muted">Yuklanmoqda…</p>;
  return (
    <>
      <TezTest key={copy?.id || 0} open={copy} info={info} bot={d.bot} notify={notify} onChange={() => { setCopy(null); reload(); reloadInfo(); }} />
      {d.tests.length > 0 && <Skaner notify={notify} onSaved={() => { setSaved((n) => n + 1); reload(); }} />}
      <details className="panel kalitli"><summary>Kaliti tayyor test</summary>
      <form className="form" onSubmit={create}>
        <p className="muted">Savollarni rasm, PDF yoki Word qilib yuklang yoki shu yerda yozing, so‘ng javoblar kalitini kiriting. O‘quvchi test kodi bilan javobini Telegram botda yuboradi, natija darhol chiqadi. Savollar Word, PDF yoki matnda to‘liq yozilgan bo‘lsa, bot ularni kod yozilganda vaqt bilan birma-bir beradi, guruhda ham. Savollar qog‘ozda bo‘lsa, fayl shart emas.</p>
        <label>Test nomi<input required minLength={2} maxLength={120} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="Masalan: Kimyo, 5-mavzu" /></label>
        <label>Savollar matni (ixtiyoriy)<textarea rows={4} maxLength={50000} value={f.text} onChange={(e) => setF({ ...f, text: e.target.value })} placeholder={'1. Savol matni\nA) … B) … C) … D) …'} /></label>
        <KeyField required value={f.key} onChange={(key) => setF((x) => ({ ...x, key }))} notify={notify} />
        <div className="dropzone small" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}>
          <Paperclip size={16} />
          <span>Savollar faylini shu yerga tashlang yoki</span>
          <label className="ghost sm">tanlang<input type="file" multiple hidden accept=".pdf,.doc,.docx,image/png,image/jpeg,image/webp" onChange={(e) => { addFiles(e.target.files); e.target.value = ''; }} /></label>
          <small className="muted">Rasm, PDF yoki Word, 4 tagacha, har biri 8 MB gacha</small>
        </div>
        {files.length > 0 && <div className="filechips">{files.map((x, i) => <span key={i}>{x.name}<button type="button" aria-label={`${x.name} faylini olib tashlash`} onClick={() => setFiles(files.filter((_, j) => j !== i))}><X size={12} /></button></span>)}</div>}
        <div className="formfoot"><small>Javob variantlari: A dan F gacha.</small><button className="primary" disabled={busy}>{busy ? 'Yuklanmoqda…' : 'Test yaratish'}</button></div>
      </form>
      </details>
      {d.bot && (
        <div className="info slim block">
          {d.linked
            ? <>Bot akkauntingizga ulangan{d.tg_username && <> (<b>@{d.tg_username}</b>)</>}. Testni to‘g‘ridan-to‘g‘ri <b>@{d.bot}</b> botiga ham yuborishingiz mumkin: savollar fayli yoki rasmini tashlang, javoblarni bot aniqlab, sizdan tasdiq so‘raydi.</>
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
                <b>{t.title}</b> {t.closed && <Badge color="gray">Yopilgan</Badge>} {t.price > 0 && <Badge color="green">{som(t.price)}</Badge>} {t.audience === 'own' && <Badge color="indigo">O‘z o‘quvchilarim</Badge>}
                <p className="muted small">{t.key.length} ta savol, {t.n} ta javob. {fmtDate(t.created_at)}{t.owner && `, ${t.owner}`}</p>
              </div>
              <div className="qactions">
                <button className="ghost sm" onClick={() => setOpen(open === t.code ? null : t.code)}>{open === t.code ? 'Yopish' : 'Natijalar'}</button>
                {t.key.length <= 90 && <button className="ghost sm" onClick={() => setPaper(paper === t.code ? null : t.code)}>Varaqa</button>}
                {!!t.quiz && <button className="ghost sm" onClick={async () => { try { setCopy(await post(`/teacher/keytests/${t.code}/copy`)); window.scrollTo(0, 0); } catch (e) { notify(e.message, true); } }}>Boshqa variant</button>}
                <button className="iconbtn" title="Narxi, nomi va kalitini tahrirlash" onClick={() => setEdit({ code: t.code, title: t.title, key: pretty(t.key), closed: t.closed, price: t.price, audience: t.audience })}><Pencil size={15} /></button>
                <button className="iconbtn" title="O‘chirish" onClick={() => window.confirm(`«${t.title}» va uning ${t.n} ta natijasi o‘chirilsinmi?`) && run(() => del('/teacher/keytests/' + t.code))}><Trash2 size={15} /></button>
              </div>
            </div>
            {paper === t.code && <VaraqaYukla test={t} notify={notify} onClose={() => setPaper(null)} />}
            {edit?.code === t.code && (
              <form className="form" onSubmit={saveEdit}>
                <label>Test nomi<input required minLength={2} maxLength={120} value={edit.title} onChange={(e) => setEdit({ ...edit, title: e.target.value })} /></label>
                <label>Javoblar kaliti<textarea required rows={3} value={edit.key} onChange={(e) => setEdit({ ...edit, key: e.target.value })} /></label>
                <div className="row3">
                  <label>Kim ishlaydi<select value={edit.audience} onChange={(e) => setEdit({ ...edit, audience: e.target.value })}>
                    <option value="all">Ommaviy: kodni bilgan hamma</option><option value="own">Faqat o‘z o‘quvchilarim</option></select></label>
                  <label>Narxi, so‘m (0 bo‘lsa bepul)<input type="number" min={0} max={1000000} step={500} required value={edit.price} onChange={(e) => setEdit({ ...edit, price: e.target.value })} /></label>
                </div>
                <p className="muted small">Pullik testni o‘quvchi botda sotib oladi. Har sotuvdan 70% sizga, 30% platformaga. Pulni «Daromadim» bo‘limida kartaga chiqarasiz.</p>
                <label className="check"><input type="checkbox" checked={edit.closed} onChange={(e) => setEdit({ ...edit, closed: e.target.checked })} /> Testni yopish (javob qabul qilinmaydi, topshirganlarga to‘g‘ri javoblar ko‘rinadi)</label>
                <div className="formfoot"><button type="button" className="ghost" onClick={() => setEdit(null)}>Bekor qilish</button><button className="primary">Saqlash</button></div>
              </form>
            )}
            {open === t.code && <><Files files={t.files} /><p className="muted small">Kalit: {pretty(t.key)}</p><Results key={saved} code={t.code} /></>}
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
