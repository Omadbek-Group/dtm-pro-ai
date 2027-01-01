import React, { useEffect, useState } from 'react';
import { Upload, FileText, RefreshCw, Trash2, KeyRound, UserPlus, Radio, Building2, Send, BookPlus, X } from 'lucide-react';
import { call, post, put, del } from '../api';
import { Badge, Bar, Empty, fmtDate, Grip, RichText, Table } from '../ui';
import { useLoad } from './Student';
import { readFile, textFile, uploadPhoto } from './English';
import { KeyField } from './KeyTests';

const L = (i) => String.fromCharCode(65 + i);
const mmss = (s) => {
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  return (h ? h + ':' : '') + String(m).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
};

/* ───────────── Imtihon jarayonini jonli kuzatish ───────────── */
export function TeacherLive({ openAttempt }) {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let alive = true;
    const load = () => call('/teacher/live').then((x) => alive && (setD(x), setErr(''))).catch((e) => alive && setErr(e.message));
    load();
    const t = setInterval(load, 10000);
    const s = setInterval(() => setTick((n) => n + 1), 1000);
    return () => { alive = false; clearInterval(t); clearInterval(s); };
  }, []);
  if (!d) return <p className="muted">{err || 'Yuklanmoqda…'}</p>;
  return (
    <>
      <p className="muted"><Radio size={14} /> Har 10 soniyada avtomatik yangilanadi. O‘quvchi javob belgilagani (avtosaqlash) shu yerda ko‘rinadi.</p>
      <div className="panel">
        <h3>Hozir yechayotganlar ({d.active.length})</h3>
        {d.active.length ? (
          <div className="tablewrap">
            <Table>
              <thead><tr><th>O‘quvchi</th><th>Imtihon</th><th>Variant</th><th>Belgilangan</th><th>Bloklar</th><th>Qolgan vaqt</th></tr></thead>
              <tbody>
                {d.active.map((a) => {
                  const left = Math.max(0, a.seconds_left - tick % 10);
                  return (
                    <tr key={a.id}>
                      <td><b>{a.student_name}</b><br /><small className="muted">{a.group_name || '—'} · boshladi {fmtDate(a.started_at)}</small></td>
                      <td>{a.title}{a.mock_id ? <Badge color="indigo">mock</Badge> : null}</td>
                      <td><Badge color="gray">{a.variant_code || '—'}</Badge>{a.leaves > 0 && <><br /><small className="leavechip" title="Imtihon oynasidan chiqishlar">⚠ {a.leaves} marta chiqdi</small></>}</td>
                      <td><div className="cellbar">{a.answered}/{a.total}<Bar value={a.total ? (a.answered / a.total) * 100 : 0} /></div></td>
                      <td><div className="blockchips">{a.blocks.map((b) => <span key={b.name}>{b.name}: <b>{b.answered}/{b.total}</b></span>)}</div></td>
                      <td><b className={left < 600 ? 'danger' : ''}>{mmss(left)}</b></td>
                    </tr>
                  );
                })}
              </tbody>
            </Table>
          </div>
        ) : <Empty>Hozir hech kim imtihon yechmayapti.</Empty>}
      </div>
      <div className="panel">
        <h3>So‘nggi 3 soatda topshirganlar</h3>
        {d.recent.length ? (
          <div className="tablewrap">
            <Table className="compact">
              <thead><tr><th>O‘quvchi</th><th>Imtihon</th><th>Ball</th><th>Rasch</th><th>Vaqt</th><th></th></tr></thead>
              <tbody>
                {d.recent.map((r) => (
                  <tr key={r.id}>
                    <td><b>{r.student_name}</b></td><td>{r.title}</td>
                    <td>{String(r.score).replace('.', ',')} / {String(r.max_score).replace('.', ',')} <small className="muted">({r.percent}%)</small></td>
                    <td>{r.rasch ? <><b>{r.rasch.ball}</b> <Badge color="teal">{r.rasch.grade}</Badge></> : '—'}</td>
                    <td>{fmtDate(r.submitted_at)}</td>
                    <td><button className="link" onClick={() => openAttempt(r.id)}>Tahlil</button></td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        ) : <Empty>Hali topshirilgan ish yo‘q.</Empty>}
      </div>
    </>
  );
}

/* Yangi akkaunt login-paroli — admin nusxa olib xodimga beradi */
function CredCard({ cred, onClose }) {
  if (!cred) return null;
  const text = `${cred.title}\nSayt: ${window.location.origin}\nLogin: ${cred.username}\nParol: ${cred.password}`;
  return (
    <div className="credcard">
      <div>
        <b>{cred.title}</b>
        <p>Login: <code>{cred.username}</code> · Parol: <code>{cred.password}</code></p>
        <small className="muted">Hozir nusxa olib, xodimga bering: xavfsizlik uchun parol faqat bir marta ko‘rsatiladi. Yo‘qolsa, jadvaldagi kalit tugmasi bilan yangisini berasiz.</small>
      </div>
      <div className="nowrap">
        <button className="ghost sm" onClick={() => navigator.clipboard?.writeText(text)}>Nusxa olish</button>
        <button className="iconbtn" onClick={onClose}>×</button>
      </div>
    </div>
  );
}

/* Login va parol taklifi (ism/fan o‘zgarsa yangilanadi, qo‘lda ham yozish mumkin) */
function useSuggest(name, subject, setPair) {
  useEffect(() => {
    if ((name || '').trim().length < 2) return undefined;
    const t = setTimeout(() => {
      call(`/admin/suggest_login?name=${encodeURIComponent(name)}&subject=${encodeURIComponent(subject || '')}`)
        .then((r) => setPair(r.username, r.password)).catch(() => {});
    }, 400);
    return () => clearTimeout(t);
  }, [name, subject]); // eslint-disable-line react-hooks/exhaustive-deps
}

/* ───────────── Dasturchi: o‘quv markazlari va ularning adminlari ───────────── */
function CentersDev({ d, reload, notify }) {
  const blank = { name: '', city: '', admin_name: '', admin_username: '', admin_password: '', admin_phone: '' };
  const [f, setF] = useState(blank);
  const [addFor, setAddFor] = useState(null);
  const [af, setAf] = useState({ admin_name: '', admin_username: '', admin_password: '', admin_phone: '' });
  const [cred, setCred] = useState(null);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  useSuggest(f.admin_name, '', (username, password) => setF((x) => ({ ...x, admin_username: username, admin_password: password })));
  useSuggest(af.admin_name, '', (username, password) => setAf((x) => ({ ...x, admin_username: username, admin_password: password })));
  const create = async (e) => {
    e.preventDefault();
    try {
      const r = await post('/admin/centers', f);
      setCred({ title: `«${f.name}» bosh admini — ${f.admin_name}`, username: r.username, password: r.password });
      setF(blank); reload();
    } catch (er) { notify(er.message, true); }
  };
  const addAdmin = async (e) => {
    e.preventDefault();
    try {
      const r = await post(`/admin/centers/${addFor.id}/admins`, af);
      setCred({ title: `«${addFor.name}» bosh admini — ${af.admin_name}`, username: r.username, password: r.password });
      setAddFor(null); reload();
    } catch (er) { notify(er.message, true); }
  };
  const remove = async (c) => {
    if (!window.confirm(`«${c.name}» o‘quv markazi va uning admin/o‘qituvchi akkauntlari o‘chirilsinmi?`)) return;
    try { await del(`/admin/centers/${c.id}`); notify('Markaz o‘chirildi'); reload(); } catch (er) { notify(er.message, true); }
  };
  return (
    <>
      <CredCard cred={cred} onClose={() => setCred(null)} />
      <div className="panel">
        <h3><Building2 size={17} /> O‘quv markazlari</h3>
        <p className="muted">Siz — dasturchi. Markazni ochib, uning bosh admini uchun login va parol berasiz. Markaz admini o‘z fan o‘qituvchilarini ochadi; o‘quvchilar ro‘yxatdan o‘tgach markazini, fanini va o‘qituvchisini tanlaydi. Har bir markaz faqat o‘z o‘quvchilari va natijalarini ko‘radi.</p>
        {d.centers.length ? (
          <div className="tablewrap">
            <Table>
              <thead><tr><th>#</th><th>Markaz</th><th>Bosh admin(lar)</th><th>O‘qituvchilar</th><th>O‘quvchilar</th><th></th></tr></thead>
              <tbody>
                {d.centers.map((c, i) => (
                  <tr key={c.id}>
                    <td>{i + 1}</td>
                    <td><b>{c.name}</b>{c.city && <><br /><small className="muted">{c.city}</small></>}</td>
                    <td>{c.admins || <span className="muted">admin yo‘q</span>}</td>
                    <td>{c.teachers}</td><td>{c.students}</td>
                    <td className="nowrap">
                      <button className="ghost sm" onClick={() => { setAddFor(c); setAf({ admin_name: '', admin_username: '', admin_password: '', admin_phone: '' }); }}>+ Admin</button>
                      <button className="iconbtn" title="Markazni o‘chirish" onClick={() => remove(c)}><Trash2 size={15} /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        ) : <Empty>Markaz yo‘q.</Empty>}
      </div>
      <form className="form panel" onSubmit={create}>
        <h3><Building2 size={17} /> Yangi o‘quv markazini ochish</h3>
        <div className="row3">
          <label>Markaz nomi<input required minLength={2} value={f.name} onChange={set('name')} placeholder="Masalan: Ilm markazi" /></label>
          <label>Shahar / tuman<input value={f.city} onChange={set('city')} placeholder="Toshkent" /></label>
          <label>Admin telefoni<input value={f.admin_phone} onChange={set('admin_phone')} /></label>
        </div>
        <div className="row3">
          <label>Bosh admin F.I.Sh<input required minLength={2} value={f.admin_name} onChange={set('admin_name')} /></label>
          <label>Admin logini <span className="hint2">— avtomatik</span><input minLength={3} value={f.admin_username} onChange={set('admin_username')} placeholder="ism yozilsa taklif qilinadi" /></label>
          <label>Admin paroli <span className="hint2">— avtomatik, o‘zgartirsa bo‘ladi</span><input minLength={8} value={f.admin_password} onChange={set('admin_password')} autoComplete="off" /></label>
        </div>
        <div className="row3"><div className="formend"><button className="primary">Markazni ochish</button></div></div>
      </form>
      {addFor && (
        <div className="modalbg" onMouseDown={(e) => e.target === e.currentTarget && setAddFor(null)}>
          <form className="modal form" onSubmit={addAdmin}>
            <Grip onClose={() => setAddFor(null)} />
            <h2>«{addFor.name}» uchun bosh admin</h2>
            <label>F.I.Sh<input required minLength={2} value={af.admin_name} onChange={(e) => setAf({ ...af, admin_name: e.target.value })} /></label>
            <label>Login <span className="hint2">— avtomatik</span><input minLength={3} value={af.admin_username} onChange={(e) => setAf({ ...af, admin_username: e.target.value })} /></label>
            <label>Parol <span className="hint2">— avtomatik</span><input minLength={8} autoComplete="off" value={af.admin_password} onChange={(e) => setAf({ ...af, admin_password: e.target.value })} /></label>
            <label>Telefon<input value={af.admin_phone} onChange={(e) => setAf({ ...af, admin_phone: e.target.value })} /></label>
            <div className="modalbtns"><button type="button" className="ghost" onClick={() => setAddFor(null)}>Bekor qilish</button><button className="primary">Qo‘shish</button></div>
          </form>
        </div>
      )}
    </>
  );
}

/* ───────────── Fanlar: admin yangi fan qo‘shadi ───────────── */
function SubjectsPanel({ notify, onChange }) {
  const [list, reload] = useLoad(() => call('/admin/subjects'));
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const add = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { const r = await post('/admin/subjects', { subject: name }); notify(r.message); setName(''); reload(); onChange(r.name); } catch (er) { notify(er.message, true); }
    setBusy(false);
  };
  const remove = async (s) => {
    if (!window.confirm(`«${s.label}» fani o‘chirilsinmi?`)) return;
    try { const r = await del('/admin/subjects/' + encodeURIComponent(s.name)); notify(r.message); reload(); onChange(); } catch (er) { notify(er.message, true); }
  };
  return (
    <div className="panel subjpanel">
      <h3><BookPlus size={17} /> Fanlar</h3>
      <div className="subjchips">
        {(list || []).map((s) => (
          <span key={s.name} className={'subjchip' + (s.custom ? ' custom' : '')} title={`${s.teachers} o‘qituvchi, ${s.questions} savol`}>
            {s.label} <small>{s.teachers} o‘qit. · {s.questions} savol</small>
            {s.custom && <button className="chipx" title="Fanni o‘chirish" onClick={() => remove(s)}><X size={13} /></button>}
          </span>
        ))}
      </div>
      <form className="subjadd form" onSubmit={add}>
        <input required minLength={2} maxLength={40} value={name} onChange={(e) => setName(e.target.value)} placeholder="Yangi fan nomi, masalan: Informatika" />
        <button className="primary" disabled={busy}>Fan qo‘shish</button>
      </form>
      <p className="muted small">Yangi fan qo‘shilgach, unga o‘qituvchi biriktirasiz va «Savollar bazasi»dan savol yuklaysiz. Fanda 10 tadan ko‘p savol bo‘lsa, o‘quvchilarga shu fan bo‘yicha mock ochiladi.</p>
    </div>
  );
}

/* ───────────── Bosh admin (dasturchi yoki markaz admini): fan o‘qituvchilari ───────────── */
export function TeachersAdmin({ notify }) {
  const [d, reload] = useLoad(() => call('/admin/teachers'));
  const blank = { name: '', username: '', password: '', subject: 'Kimyo', phone: '', center_id: '' };
  const [f, setF] = useState(blank);
  const [cred, setCred] = useState(null);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  useSuggest(f.name, f.subject, (username, password) => setF((x) => ({ ...x, username, password })));
  const create = async (e) => {
    e.preventDefault();
    try {
      const r = await post('/admin/teachers', { ...f, center_id: f.center_id ? Number(f.center_id) : null });
      setCred({ title: `${f.subject} o‘qituvchisi — ${f.name}`, username: r.username, password: r.password });
      setF({ ...blank, subject: f.subject, center_id: f.center_id }); reload();
    } catch (er) { notify(er.message, true); }
  };
  const reset = async (t) => {
    if (!window.confirm(`${t.name} uchun yangi parol berilsinmi? Eski parol ishlamay qoladi.`)) return;
    try {
      const r = await post(`/admin/teachers/${t.id}/password`, {});
      setCred({ title: `${t.name} — yangi parol`, username: t.username, password: r.password });
      reload(); window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (er) { notify(er.message, true); }
  };
  const remove = async (t) => {
    if (!window.confirm(`${t.name} (${t.role_label}) o‘chirilsinmi? Uning savollari bazada qoladi.`)) return;
    try { await del(`/admin/teachers/${t.id}`); notify('Akkaunt o‘chirildi.'); reload(); } catch (er) { notify(er.message, true); }
  };
  const setCenter = async (t, cid) => {
    try { const r = await put(`/admin/teachers/${t.id}/center`, { center_id: Number(cid) }); notify(r.message); reload(); } catch (er) { notify(er.message, true); }
  };
  if (!d) return <p className="muted">Yuklanmoqda…</p>;
  const myCenter = d.centers.find((c) => c.id === d.my_center);
  return (
    <>
      <CredCard cred={cred} onClose={() => setCred(null)} />
      {d.is_dev ? <CentersDev d={d} reload={reload} notify={notify} /> : (
        <div className="info slim"><div><b><Building2 size={16} /> {myCenter?.name}</b><p>Siz shu markazning bosh adminisiz. Siz ochgan o‘qituvchilar va shu markazni tanlagan o‘quvchilar faqat sizga ko‘rinadi.</p></div></div>
      )}
      <SubjectsPanel notify={notify} onChange={(s) => { reload(); if (s) setF((x) => ({ ...x, subject: s })); }} />
      <form className="form panel" onSubmit={create}>
        <h3><UserPlus size={17} /> Yangi fan o‘qituvchisi</h3>
        <div className="row3">
          <label>F.I.Sh<input required minLength={2} value={f.name} onChange={set('name')} /></label>
          <label>Fani<select value={f.subject} onChange={set('subject')}>{d.subjects.map((s) => <option key={s} value={s}>{s}</option>)}</select></label>
          <label>Telefon<input value={f.phone} onChange={set('phone')} /></label>
        </div>
        <div className="row3">
          <label>Login <span className="hint2">— avtomatik</span><input minLength={3} value={f.username} onChange={set('username')} placeholder="ism yozilsa taklif qilinadi" /></label>
          <label>Parol <span className="hint2">— avtomatik, o‘zgartirsa bo‘ladi</span><input minLength={8} value={f.password} onChange={set('password')} autoComplete="off" /></label>
          {d.is_dev ? (
            <label>O‘quv markazi<select required value={f.center_id} onChange={set('center_id')}>
              <option value="">— tanlang —</option>
              {d.centers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select></label>
          ) : <label>O‘quv markazi<input disabled value={myCenter?.name || ''} /></label>}
        </div>
        <div className="row3"><div className="formend"><button className="primary">Qo‘shish</button></div></div>
      </form>
      <div className="panel">
        {d.teachers.length ? (
          <div className="tablewrap">
            <Table>
              <thead><tr><th>Xodim</th><th>Fan / rol</th><th>Login / parol</th><th>O‘quv markazi</th><th>O‘quvchilari</th><th>Savollar</th><th>Natijalar</th><th></th></tr></thead>
              <tbody>
                {d.teachers.map((t) => {
                  const dev = t.is_admin && !t.center_id;
                  const canEdit = !t.me && !dev && (d.is_dev || !t.is_admin);
                  return (
                    <tr key={t.id}>
                      <td><b>{t.name}</b>{t.me && ' (siz)'}<br /><small className="muted" translate="no">{t.username}{t.phone && ' · ' + t.phone}</small></td>
                      <td>{t.is_admin ? <Badge color={dev ? 'indigo' : 'amber'}>{t.role_label}</Badge> : <Badge color="teal">{t.subject}</Badge>}</td>
                      <td className="credcell"><code>{t.username}</code><br />
                        {t.temp_password ? <small className="muted">vaqtinchalik parol, hali o‘zgartirilmagan</small>
                          : t.password_changed ? <small className="muted">o‘zi o‘zgartirgan</small> : null}</td>
                      <td>{dev ? 'hammasi' : d.is_dev && !t.is_admin ? (
                        <select className="smallselect" value={t.center_id || ''} onChange={(e) => setCenter(t, e.target.value)}>
                          {d.centers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                        </select>) : (t.center_name || '—')}</td>
                      <td>{t.is_admin ? '—' : t.students}</td>
                      <td>{t.is_admin ? '—' : t.questions}</td>
                      <td>{t.is_admin ? '—' : t.results}</td>
                      <td className="nowrap">{canEdit && <>
                        <button className="iconbtn" title="Yangi parol berish" onClick={() => reset(t)}><KeyRound size={15} /></button>
                        <button className="iconbtn" title="O‘chirish" onClick={() => remove(t)}><Trash2 size={15} /></button>
                      </>}</td>
                    </tr>
                  );
                })}
              </tbody>
            </Table>
          </div>
        ) : <Empty>O‘qituvchilar yo‘q.</Empty>}
      </div>
    </>
  );
}

/* ───────────── Test yuklash: fayl, yozma matn yoki surat ───────────── */
const NO_KEY = 'to‘g‘ri javob belgilanmagan';
const WAYS = [['file', 'Word yoki PDF'], ['text', 'Yozma matn'], ['photo', 'Surat']];
export function ImportPanel({ user, subjects, onDone, notify }) {
  const [way, setWay] = useState('file');
  const [file, setFile] = useState(null);
  const [text, setText] = useState('');
  const [photos, setPhotos] = useState([]);
  const [key, setKey] = useState('');
  const [busy, setBusy] = useState(false);
  const [prev, setPrev] = useState(null);
  const [meta, setMeta] = useState({ subject: user.subject || 'Kimyo', topic: '', source: '', pool: '' });

  // Alohida kalit savol raqami bo‘yicha qo‘yiladi va fayldagi belgidan ustun turadi
  const withKey = async (qs) => {
    if (!key.trim()) return qs;
    const { answers } = await post('/teacher/key/read', { filename: 'kalit.txt', data: await readFile(textFile(key, 'kalit.txt')) });
    return qs.map((q) => (q.options[(answers[q.num] || ' ').charCodeAt(0) - 65] === undefined ? q : { ...q, answer: answers[q.num] }));
  };
  const today = new Date().toLocaleDateString('ru-RU');
  const preview = async () => {
    const src = way === 'text' ? textFile(text, `Yozma savollar ${today}.txt`) : file;
    if (way !== 'photo' && src.size > 8 * 1024 * 1024) { notify('Fayl juda katta (maksimum 8 MB)', true); return; }
    setBusy(true);
    try {
      let found;
      if (way === 'photo') {
        found = { source: `Surat savollar ${today}`, questions: [] };
        for (const p of photos) found.questions.push({ num: found.questions.length + 1, prompt: await uploadPhoto(p), options: ['A', 'B', 'C', 'D'], answer: null, warnings: [NO_KEY] });
      } else found = await post('/teacher/questions/import/preview', { filename: src.name, data: await readFile(src) });
      const qs = await withKey(found.questions);
      const ready = qs.filter(valid).length;
      setPrev(qs.map((q) => ({ ...q, keep: true })));
      setMeta((m) => ({ ...m, source: found.source }));
      notify(`${qs.length} ta savol topildi, ${ready} tasi tayyor.${qs.length - ready ? ' Belgilangan savollarni tekshiring.' : ''}`);
    } catch (e) { notify(e.message, true); }
    setBusy(false);
  };
  const applyKey = async () => { try { setPrev(await withKey(prev)); notify('Kalit qo‘yildi. Javoblarni tekshirib oling.'); } catch (e) { notify(e.message, true); } };
  const pick = (w) => { setWay(w); setPrev(null); };
  const has = { file: !!file, text: !!text.trim(), photo: photos.length > 0 }[way];
  const upd = (i, patch) => setPrev(prev.map((q, j) => (j === i ? { ...q, ...patch } : q)));
  const valid = (q) => q.prompt.trim() && q.options.length >= 2 && q.options.every((o) => o.trim()) && q.answer;
  const chosen = (prev || []).filter((q) => q.keep);
  const save = async () => {
    const bad = chosen.filter((q) => !valid(q));
    if (bad.length) { notify(`${bad.map((q) => q.num).join(', ')}-savollarda javob yoki variant yetishmaydi — tuzating yoki belgini olib tashlang`, true); return; }
    setBusy(true);
    try {
      const r = await post('/teacher/questions/bulk', {
        subject: meta.subject, topic: meta.topic, source: meta.source || `Test ${today}`, pool: meta.pool,
        questions: chosen.map((q) => ({ prompt: q.prompt, options: q.options, answer: q.answer })),
      });
      notify(r.message);
      setPrev(null); setFile(null); setText(''); setPhotos([]); setKey('');
      onDone(r.subject);
    } catch (e) { notify(e.message, true); }
    setBusy(false);
  };

  return (
    <div className="panel form importer">
      <h3><Upload size={17} /> Test yuklash</h3>
      <div className="seg wrap" role="group" aria-label="Yuklash usuli">{WAYS.map(([k, l]) => <button type="button" key={k} className={way === k ? 'on' : ''} aria-pressed={way === k} onClick={() => pick(k)}>{l}</button>)}</div>
      {way === 'photo' ? <p className="muted small">
        Har bir savolni alohida suratga oling: savol va A, B, C, D variantlari suratda ko‘rinib tursin. Keyin har suratning to‘g‘ri javobini belgilaysiz
        yoki kalitni kiritasiz (1-surat = 1-savol). Bir varaqda ko‘p savol bo‘lsa, «Kalitli test» qulayroq.
      </p> : <p className="muted small">
        Savollar <b>«1. Savol matni»</b>, variantlar <b>«A) …  B) …»</b> ko‘rinishida bo‘lsin. To‘g‘ri javob: savol ostida <b>«Javob: B»</b>,
        variant oldida <b>«*B)»</b>, Word’da variantni rang bilan bo‘yash yoki oxirida <b>«Javoblar: 1-A 2-C …»</b>. Kalit alohida bo‘lsa, pastda kiriting.
        Yuklangan savollar bazaga «to‘plam» bo‘lib tushadi va har o‘quvchiga aralashtirilgan alohida variant bo‘lib beriladi.
        Rasmlar va Word formulalari ham olinadi (ko‘rinishi pastda chiqadi). MathType (WMF) formulalari ko‘rinmaydi — ularni rasm qilib qo‘ying.
      </p>}
      <div className="row3">
        {way === 'file' && <label key="file">Fayl (.pdf, .docx, .txt)<input type="file" accept=".pdf,.docx,.txt" onChange={(e) => { setFile(e.target.files[0] || null); setPrev(null); }} /></label>}
        {way === 'photo' && <label key="photo">Suratlar (50 tagacha)<input type="file" multiple accept="image/png,image/jpeg,image/webp" onChange={(e) => {
          if (e.target.files.length > 50) notify('Bir martada 50 tagacha surat yuklanadi, qolgani olinmadi', true);
          setPhotos([...e.target.files].slice(0, 50)); setPrev(null);
        }} /></label>}
        <label>Fan{user.is_admin
          ? <select value={meta.subject} onChange={(e) => setMeta({ ...meta, subject: e.target.value })}>{subjects.map((s) => <option key={s}>{s}</option>)}</select>
          : <input disabled value={user.subject} />}</label>
      </div>
      {way === 'text' && <label>Savollar matni<textarea rows={8} maxLength={500000} value={text} onChange={(e) => { setText(e.target.value); setPrev(null); }} placeholder={'1. Savol matni\nA) … B) … C) … D) …\nJavob: B'} /></label>}
      <KeyField value={key} onChange={setKey} notify={notify} />
      <div className="formfoot"><small>Kalit ixtiyoriy: javoblarni keyin ham belgilash mumkin.</small>
        <div>{prev && key.trim() && <button className="ghost" disabled={busy} onClick={applyKey}>Kalitni qo‘yish</button>}
          <button className="primary" disabled={!has || busy} onClick={preview}><FileText size={15} /> {busy && !prev ? 'O‘qilmoqda…' : 'Savollarni o‘qish'}</button></div></div>
      {prev && (
        <>
          <div className="row3">
            <label>To‘plam nomi (mockda tanlash uchun)<input value={meta.source} onChange={(e) => setMeta({ ...meta, source: e.target.value })} /></label>
            <label>Mavzu (ixtiyoriy)<input value={meta.topic} onChange={(e) => setMeta({ ...meta, topic: e.target.value })} /></label>
            <label>Qaysi imtihon uchun<select value={meta.pool} onChange={(e) => setMeta({ ...meta, pool: e.target.value })}>
              <option value="">Umumiy (DTM va sertifikat)</option><option value="dtm">Faqat DTM</option><option value="cert">Faqat Milliy sertifikat</option>{['Ingliz tili', 'Matematika'].includes(meta.subject) && <option value="sat">Faqat SAT</option>}
            </select></label>
          </div>
          <div className="formfoot"><span />
            <div><button className="primary" disabled={busy || !chosen.length} onClick={save}>Bazaga saqlash ({chosen.length} ta)</button></div>
          </div>
          {prev.map((q, i) => (
            <div className={'qrow ' + (q.warnings.length && !valid(q) ? 'warnrow' : '')} key={i}>
              <input type="checkbox" checked={q.keep} onChange={(e) => upd(i, { keep: e.target.checked })} title="Saqlansinmi" />
              <div>
                <textarea rows={2} value={q.prompt} onChange={(e) => upd(i, { prompt: e.target.value })} />
                {/\[\[img:|\^\{|_\{/.test(q.prompt + q.options.join(' ')) && (
                  <div className="preview"><RichText text={q.prompt} />
                    <div className="rqopts">{q.options.map((o, j) => <span key={j} className={q.answer === L(j) ? 'right' : ''}><b>{L(j)}</b> <RichText text={o} /></span>)}</div>
                  </div>
                )}
                <div className="optedit">
                  {q.options.map((o, j) => (
                    <label key={j} className={q.answer === L(j) ? 'right' : ''}>
                      <span><input type="radio" name={'imp' + i} checked={q.answer === L(j)} onChange={() => upd(i, { answer: L(j) })} /> {L(j)}</span>
                      <input value={o} onChange={(e) => { const opts = [...q.options]; opts[j] = e.target.value; upd(i, { options: opts }); }} />
                    </label>
                  ))}
                </div>
                {q.warnings.some((w) => !q.answer || w !== NO_KEY) && <small className="error">{q.num}-savol: {q.warnings.filter((w) => !q.answer || w !== NO_KEY).join(', ')}</small>}
              </div>
            </div>
          ))}
        </>
      )}
    </div>
  );
}

/* ───────────── Mock Rasch boshqaruvi ───────────── */
export function RaschButtons({ mock, notify, reload }) {
  const run = async (reset) => {
    if (reset && !window.confirm('Rasch bekor qilinsinmi? Ballar dastlabki (taxminiy) holatiga, savol qiyinliklari asl holiga qaytadi.')) return;
    try {
      const r = await post(`/teacher/mocks/${mock.id}/rasch${reset ? '/reset' : ''}`, {});
      notify(r.message);
      reload();
    } catch (e) { notify(e.message, true); }
  };
  return (
    <>
      <button className="link" onClick={() => run(false)} title="Rasch’ni hozir hisoblash"><RefreshCw size={13} /> Rasch</button>
      {mock.rasch_at && <>{' · '}<button className="link" onClick={() => run(true)}>Asl holiga</button></>}
    </>
  );
}


/* ───────────── Telegram kanal: majburiy obuna sozlamasi ───────────── */
function ChannelStatus({ status }) {
  if (!status || !status.message) return null;
  const cls = status.ok === true ? 'ok' : status.ok === false ? 'bad' : '';
  return <p className={'chstatus ' + cls}>{status.message}</p>;
}

function ChannelForm({ label, initial, status, onSave }) {
  const [v, setV] = useState(initial || '');
  const [busy, setBusy] = useState(false);
  useEffect(() => setV(initial || ''), [initial]);
  const save = async (val) => { setBusy(true); await onSave(val); setBusy(false); };
  return (
    <div className="chform">
      <label>{label}<input value={v} onChange={(e) => setV(e.target.value)} placeholder="@birinchi_kanal @ikkinchi_kanal" /></label>
      <div className="nowrap">
        <button className="primary sm" disabled={busy} onClick={() => save(v)}>Saqlash</button>
        {initial && <button className="ghost sm" disabled={busy} onClick={() => { setV(''); save(''); }}>O‘chirish</button>}
      </div>
      <ChannelStatus status={status} />
    </div>
  );
}

export function TelegramSettings({ notify }) {
  const [d, reload] = useLoad(() => call('/staff/telegram'));
  // Telegram’dan qaytganda ulangan kanal o‘zi ko‘rinadi
  useEffect(() => { window.addEventListener('focus', reload); return () => window.removeEventListener('focus', reload); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return <div className="panel"><p className="muted">Yuklanmoqda…</p></div>;
  const link = async () => {
    try { window.open((await post('/me/telegram/link', {})).url, '_blank', 'noopener'); notify('Telegram’da «Start» bosing, so‘ng shu sahifaga qayting.'); } catch (e) { notify(e.message, true); }
  };
  const run = (fn) => async (val) => {
    try { const r = await fn(val); notify(r.message); reload(); } catch (e) { notify(e.message, true); }
  };
  return (
    <>
      <div className="panel">
        <h3><Send size={17} /> Majburiy obuna — Telegram kanal</h3>
        <p className="muted">Kanal kiritilsa, o‘quvchi saytga kirganda avval shu kanalga obuna bo‘ladi, so‘ng imtihon va yozma ishlarni ocha oladi.
          O‘quvchi o‘z <b>o‘quv markazi</b> kanaliga va tanlagan <b>o‘qituvchisi</b> kanaliga (agar qo‘shilgan bo‘lsa) obuna bo‘ladi.</p>
        {d.bot.enabled ? (
          <div className="info slim block">Bot ulangan: <b>@{d.bot.username || '…'}</b>{d.bot.error && ' — ' + d.bot.error}. Obuna haqiqatan tekshiriladi.
            Botni har bir kanalga <b>admin</b> qilib qo‘shing (huquq kerak emas, faqat admin bo‘lsa yetadi).</div>
        ) : (
          <div className="info slim block">Telegram bot hali ulanmagan — o‘quvchi kanalni ochib, «Obuna bo‘ldim» tugmasi bilan tasdiqlaydi (tekshirilmaydi).
            Haqiqiy tekshiruv uchun dasturchi serverga <code>TELEGRAM_BOT_TOKEN</code> qo‘shadi.</div>
        )}
        {d.bot.add_url && (
          <ol className="tgsteps">
            <li><b>Telegram’ingizni ulang</b>{d.bot.linked
              ? <Badge color="green">ulangan{d.bot.tg_username && ` @${d.bot.tg_username}`}</Badge>
              : <button className="primary sm" onClick={link}><Send size={14} /> Telegram’ni ulash</button>}</li>
            <li><b>Botni kanalingizga admin qiling, kanal o‘zi ulanadi</b>{d.bot.linked
              && <a className="primary sm btnlink" href={d.bot.add_url} target="_blank" rel="noopener noreferrer"><Send size={14} /> Kanalga qo‘shish</a>}</li>
          </ol>
        )}
      </div>
      {d.platform.editable ? (
        <div className="panel">
          <h3>Platforma kanallari</h3>
          <ChannelForm label="Barcha markazlarning barcha o‘quvchilari uchun majburiy. Bir nechta bo‘lsa, orasiga bo‘sh joy qo‘ying, postlar birinchisiga chiqadi" initial={d.platform.channel} status={d.platform.status}
            onSave={run((v) => put('/staff/telegram/platform', { channel: v }))} />
        </div>
      ) : d.platform.channel && (
        <div className="info slim block">Platforma kanali (barcha o‘quvchilar uchun): <b>{d.platform.channel}</b></div>
      )}
      {d.can_own && (
        <div className="panel">
          <h3>Mening kanallarim</h3>
          <ChannelForm label="Sizni tanlagan o‘quvchilar uchun majburiy. Bir nechta bo‘lsa, orasiga bo‘sh joy qo‘ying" initial={d.channel} status={d.status}
            onSave={run((v) => put('/staff/telegram/me', { channel: v }))} />
        </div>
      )}
      {d.centers.length > 0 && (
        <div className="panel">
          <h3><Building2 size={17} /> O‘quv markazi kanallari</h3>
          {d.centers.map((c) => (
            <ChannelForm key={c.id} label={c.name + ': shu markaz o‘quvchilari uchun majburiy. Bir nechta bo‘lsa, orasiga bo‘sh joy qo‘ying'} initial={c.channel} status={c.status}
              onSave={run((v) => put(`/staff/telegram/center/${c.id}`, { channel: v }))} />
          ))}
        </div>
      )}
    </>
  );
}
