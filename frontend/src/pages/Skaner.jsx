import React, { useState } from 'react';
import { Printer, ScanLine, X } from 'lucide-react';
import { call, download, post } from '../api';
import { Badge } from '../ui';
import { readFile, shrinkPhoto } from './English';
import { useLoad } from './Student';

/* Qog‘oz javob varaqasini yuklab olish: ismsiz bitta yoki har o‘quvchiga o‘zining ismi va raqami bilan */
export function VaraqaYukla({ test, notify, onClose }) {
  const [students] = useLoad(() => call('/teacher/students'));
  const [who, setWho] = useState('');
  const [busy, setBusy] = useState(false);
  const mine = (students || []).filter((s) => s.mine !== false);
  const groups = [...new Set(mine.map((s) => s.group_name).filter(Boolean))].sort();
  const get = async () => {
    setBusy(true);
    try { await download(`/teacher/keytests/${test.code}/sheet?who=${encodeURIComponent(who)}`, `varaqa_${test.code}.pdf`); } catch { notify('Varaqa yuklanmadi. Bu ro‘yxatda o‘quvchi borligini tekshiring yoki ismsiz varaqani oling.', true); }
    setBusy(false);
  };
  return (
    <div className="varaqabox">
      <label>Kimlar uchun<select value={who} onChange={(e) => setWho(e.target.value)}>
        <option value="">Ismsiz varaqa (nusxalab tarqatiladi)</option>
        {mine.length > 0 && <option value="*">Hamma o‘quvchilarim: {mine.length} ta</option>}
        {groups.map((g) => <option key={g} value={g}>{g} guruhi: {mine.filter((s) => s.group_name === g).length} ta</option>)}
      </select></label>
      <div className="qactions"><button type="button" className="primary" disabled={busy} onClick={get}><Printer size={16} /> {busy ? 'Tayyorlanmoqda…' : 'PDF yuklab olish'}</button><button type="button" className="iconbtn" aria-label="Yopish" onClick={onClose}><X size={16} /></button></div>
      <p className="muted small">Ismli varaqada o‘quvchi raqami bo‘yab qo‘yilgan: suratdan kimniki ekani o‘zi aniqlanadi. A4 qog‘ozda, 100% o‘lchamda chop eting.</p>
    </div>
  );
}

/* Bo‘yalgan varaqalar surati → natija. Ustoz ko‘rib chiqib saqlaydi */
export function Skaner({ notify, onSaved }) {
  const [students] = useLoad(() => call('/teacher/students'));
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState('');
  const scan = async (list) => {
    const files = [...list].slice(0, 20);
    let n = 0;
    for (const f of files) {      // bittadan: surat ko‘p bo‘lsa ham natija chiqib boradi
      n += 1;
      setBusy(`${n} / ${files.length} o‘qilyapti…`);
      try {
        const file = f.type.startsWith('image/') ? await shrinkPhoto(f, 2200) : { filename: f.name, data: await readFile(f) };
        const got = await post('/teacher/sheets/read', { files: [file] });
        setRows((cur) => [...cur, ...got.map((r, i) => ({ ...r, file: f.name, id: `${Date.now()}-${n}-${i}` }))]);
      } catch (e) { notify(`${f.name}: ${e.message}`, true); }
    }
    setBusy('');
  };
  const edit = (id, patch) => setRows((cur) => cur.map((r) => (r.id === id ? { ...r, ...patch } : r)));
  const ready = rows.filter((r) => r.code && r.student && !r.done);
  const save = async () => {
    setBusy('Saqlanmoqda…');
    try {
      const r = await post('/teacher/sheets/save', { rows: ready.map((x) => ({ code: x.code, student_id: x.student.id, answers: x.answers })) });
      notify(r.message);
      setRows((cur) => cur.filter((x) => !ready.includes(x)));
      onSaved();
    } catch (e) { notify(e.message, true); }
    setBusy('');
  };
  return (
    <div className="panel form">
      <h3>Qog‘oz varaqalarni skanerlash</h3>
      <p className="muted">Bo‘yalgan varaqalarni suratga oling yoki skaner qiling. To‘rt burchakdagi qora kvadratlar ko‘rinib tursin, qiyshiq bo‘lsa ham o‘qiladi. Varaqani pastdagi ro‘yxatda har testning «Varaqa» tugmasidan olasiz.</p>
      <div className="dropzone small" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); scan(e.dataTransfer.files); }}>
        <ScanLine size={18} /><span>{busy || 'Suratlarni shu yerga tashlang yoki'}</span>
        <label className="primary sm">tanlang<input type="file" multiple hidden disabled={!!busy} accept="image/png,image/jpeg,image/webp,.pdf" onChange={(e) => { scan(e.target.files); e.target.value = ''; }} /></label>
        <small className="muted">JPG, PNG yoki PDF, bir martada 20 tagacha</small>
      </div>
      {rows.map((r) => (r.error
        ? <div className="skanrow" key={r.id}><div><b>{r.file}</b><p className="error">{r.error}</p></div><button type="button" className="iconbtn" aria-label="Olib tashlash" onClick={() => setRows(rows.filter((x) => x !== r))}><X size={15} /></button></div>
        : <Natija key={r.id} r={r} students={(students || [])} edit={(p) => edit(r.id, p)} drop={() => setRows(rows.filter((x) => x !== r))} />))}
      {rows.length > 0 && <div className="formfoot"><small>{ready.length} ta varaqa saqlashga tayyor</small><button type="button" className="primary" disabled={!ready.length || !!busy} onClick={save}>Natijalarni saqlash</button></div>}
    </div>
  );
}

function Natija({ r, students, edit, drop }) {
  const [open, setOpen] = useState(r.answers.includes('?'));
  const right = [...r.answers].filter((a, i) => a === r.key[i]).length;
  const doubt = [...r.answers].map((a, i) => (a === '?' ? i + 1 : 0)).filter(Boolean);
  const set = (i, a) => edit({ answers: r.answers.slice(0, i) + a + r.answers.slice(i + 1) });
  return (
    <div className="skanrow">
      <div>
        <b>{r.title}</b> <span className="muted small">{r.code}</span> {r.done && <Badge color="gray">Oldin topshirgan</Badge>}
        <label>O‘quvchi<select value={r.student?.id || ''} onChange={(e) => { const s = students.find((x) => String(x.id) === e.target.value); edit({ student: s ? { id: s.id, name: s.name } : null, done: false }); }}>
          <option value="">Tanlang</option>
          {r.student && !students.some((s) => s.id === r.student.id) && <option value={r.student.id}>{r.student.name}</option>}
          {students.map((s) => <option key={s.id} value={s.id}>{s.name}{s.group_name && `, ${s.group_name}`}</option>)}
        </select></label>
        {doubt.length > 0 && <p className="error">Ikki belgi qo‘yilgan: {doubt.join(', ')}-savol. Javobini tanlang, aks holda javobsiz hisoblanadi.</p>}
        <button type="button" className="link" onClick={() => setOpen(!open)}>{open ? 'Javoblarni yopish' : 'Javoblarni ko‘rish'}</button>
        {open && <div className="skanans">{[...r.answers].map((a, i) => (
          <label key={i} className={a === r.key[i] ? 'ok' : a === '-' ? '' : 'no'}><span>{i + 1}</span>
            <select aria-label={`${i + 1}-savol javobi`} value={a} onChange={(e) => set(i, e.target.value)}>{a === '?' && <option value="?">?</option>}<option value="-">–</option>{[...r.letters].map((x) => <option key={x}>{x}</option>)}</select></label>
        ))}</div>}
      </div>
      <div className="skanball"><b>{right}/{r.total}</b><small>{Math.round((right / r.total) * 100)}%</small><button type="button" className="iconbtn" aria-label="Olib tashlash" onClick={drop}><X size={15} /></button></div>
    </div>
  );
}
