import React, { useState } from 'react';
import { Wallet, Upload, Copy, Check, Clock, XCircle, Gift, ArrowDownLeft, ArrowUpRight, CreditCard, ShieldCheck, Plus, Minus } from 'lucide-react';
import { API, call, post, put } from '../api';
import { Badge, Empty, Stat, fmtDate, Grip, Table } from '../ui';
import { useLoad } from './Student';
import { readFile } from './English';
import { PayoutsAdmin } from './Daromad';

export const som = (n) => `${Number(n || 0).toLocaleString('ru-RU').replace(/,/g, ' ')} so‘m`;
const mediaUrl = (u) => (u ? API.replace(/\/api$/, '') + u : '');
const QUICK = [10000, 20000, 50000, 100000];
const TX = {
  topup: ['Hamyon to‘ldirildi', 'green', ArrowDownLeft],
  admin: ['Administrator', 'indigo', ArrowDownLeft],
  exam: ['Imtihon', 'gray', ArrowUpRight],
  mock: ['Mock to‘lovi', 'gray', ArrowUpRight],
  refund: ['Pul qaytarildi', 'green', ArrowDownLeft],
  test: ['Ustoz testi', 'gray', ArrowUpRight],
  free: ['Bepul sinov', 'teal', Gift],
  qaytim: ['Payme orqali qaytarildi', 'gray', ArrowUpRight],
};
const TSTATE = { pending: ['Tekshirilmoqda', 'amber', Clock], approved: ['Tasdiqlandi', 'green', Check], rejected: ['Rad etildi', 'red', XCircle] };

/* Yuqori paneldagi hamyon qoldig‘i */
export function BalanceChip({ user, onClick }) {
  return (
    <button className="balancechip" onClick={onClick} title="Hamyon">
      <Wallet size={15} /> {som(user.balance)}
    </button>
  );
}

/* ───────────── O‘quvchi: hamyon ───────────── */
export function WalletPage({ notify }) {
  const [w, reload] = useLoad(() => call('/wallet'));
  const [amount, setAmount] = useState(20000);
  const [file, setFile] = useState(null);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  if (!w) return <p className="muted">Yuklanmoqda…</p>;
  const card = w.pay_to || {};
  const copy = async () => {
    try { await navigator.clipboard.writeText((card.card || '').replace(/\s/g, '')); setCopied(true); setTimeout(() => setCopied(false), 1500); } catch { /* */ }
  };
  const send = async (e) => {
    e.preventDefault();
    if (!file) { notify('Chek rasmini tanlang', true); return; }
    setBusy(true);
    try {
      const data = await readFile(file);
      const r = await post('/wallet/topup', { amount: Number(amount), receipt: { filename: file.name, data }, note });
      notify(r.message); setFile(null); setNote(''); reload();
    } catch (er) { notify(er.message, true); }
    setBusy(false);
  };
  const payme = async () => {
    setBusy(true);
    try { window.location.href = (await post('/wallet/payme', { amount: Number(amount) })).url; } catch (er) { notify(er.message, true); setBusy(false); }
  };
  const sums = (
    <div className="quickamt">
      {QUICK.map((q) => <button type="button" key={q} className={Number(amount) === q ? 'on' : ''} onClick={() => setAmount(q)}>{som(q)}</button>)}
      <input type="number" aria-label="Summa, so‘m" min={w.limits.min} max={w.limits.max} step={1000} value={amount} onChange={(e) => setAmount(e.target.value)} />
    </div>
  );
  const p = w.prices || {};
  return (
    <>
      <div className="walletgrid">
        <div className="walletcard">
          <span className="eyebrow light">Hamyon qoldig‘i</span>
          <b>{som(w.balance)}</b>
          <div className="walletmeta">
            {w.free_left > 0 && <span><Gift size={14} /> {w.free_left} ta bepul sinov bor</span>}
            {!w.practice_paid && <span><Check size={14} /> Amaliy testlar hozir bepul</span>}
          </div>
          <small>Imtihon boshlanganda narxi hamyondan avtomatik yechiladi. To‘lov tasdiqlanishi bilan hamyonga tushadi.</small>
        </div>
        <div className="panel pricecheat">
          <h3>Narxlar</h3>
          <Table className="compact pricetable">
            <thead><tr><th></th><th>Listening</th><th>Reading</th><th>Writing</th><th>To‘liq</th></tr></thead>
            <tbody>
              {[['ielts', 'IELTS'], ['cefr', 'Multilevel'], ['daraja', 'Goethe / HSK / TOPIK']].map(([k, l]) => (
                <tr key={k}><td><b>{l}</b></td><td>{som(p[k]?.listening)}</td><td>{som(p[k]?.reading)}</td><td>{som(p[k]?.writing)}</td><td><b>{som(p[k]?.full)}</b></td></tr>
              ))}
            </tbody>
          </Table>
          <div className="cheatrow"><span>DTM testi (90 savol)</span><b>{som(p.dtm?.full)}</b></div>
          <div className="cheatrow"><span>Fan sertifikati</span><b>{som(p.subject?.full)}</b></div>
          <div className="cheatrow"><span>SAT (98 savol)</span><b>{som(p.sat?.full)}</b></div>
        </div>
      </div>

      {w.payme && (
        <form className="panel topupform" onSubmit={(e) => { e.preventDefault(); payme(); }}>
          <h3><CreditCard size={18} /> Payme orqali to‘ldirish</h3>
          {sums}
          <div className="formfoot"><small><ShieldCheck size={14} /> Karta ma’lumotini Payme sahifasida kiritasiz. Pul hamyonga o‘zi tushadi, chek kerak emas.</small>
            <button className="primary nowrap" disabled={busy}>{busy ? 'Ochilmoqda…' : 'Payme’da to‘lash'}</button></div>
        </form>
      )}
      {(!w.payme || card.card) && <form className="panel topupform" onSubmit={send}>
        <h3><CreditCard size={18} /> {w.payme ? 'Karta va chek orqali' : 'Hamyonni to‘ldirish'}</h3>
        <ol className="paysteps">
          <li>
            <b>Summani tanlang</b>
            {sums}
          </li>
          <li>
            <b>Kartaga o‘tkazing</b> (Click, Payme, Uzum yoki bank ilovasi orqali)
            {card.card ? (
              <div className="paycard">
                <div><span className="cardno">{card.card}</span><small>{card.holder}{card.owner && ` · ${card.owner}`}</small></div>
                <button type="button" className="ghost sm" onClick={copy}>{copied ? <><Check size={14} /> Nusxalandi</> : <><Copy size={14} /> Nusxalash</>}</button>
              </div>
            ) : <p className="warn">To‘lov kartasi hali kiritilmagan — o‘quv markaz administratoriga murojaat qiling yoki naqd to‘lang.</p>}
            {card.note && <p className="muted small">{card.note}</p>}
          </li>
          <li>
            <b>Chek (skrinshot) rasmini yuklang</b>
            <label className="filepick">
              <Upload size={16} /> {file ? file.name : 'Rasm tanlash (PNG / JPG)'}
              <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => setFile(e.target.files?.[0] || null)} hidden />
            </label>
            <input className="noteinput" value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} placeholder="Izoh: qaysi kartadan o‘tkazdingiz" />
          </li>
        </ol>
        <div className="formfoot"><small><ShieldCheck size={14} /> Administrator chekni tekshirib tasdiqlaydi — odatda bir necha daqiqada.</small>
          <button className="primary" disabled={busy || !card.card}>{busy ? 'Yuborilmoqda…' : 'To‘lovni yuborish'}</button></div>
      </form>}

      {w.topups.length > 0 && (
        <div className="panel">
          <h3>To‘lov so‘rovlarim</h3>
          <div className="tablewrap"><Table className="compact">
            <thead><tr><th>Sana</th><th>Summa</th><th>Holat</th><th>Chek</th></tr></thead>
            <tbody>{w.topups.map((t) => {
              const [l, c, I] = TSTATE[t.status] || TSTATE.pending;
              return (
                <tr key={t.id}>
                  <td>{fmtDate(t.created_at)}</td>
                  <td><b>{som(t.amount)}</b></td>
                  <td><Badge color={c}><I size={12} /> {l}</Badge>{t.reason && <><br /><small className="muted">{t.reason}</small></>}</td>
                  <td>{t.receipt_url && <a href={mediaUrl(t.receipt_url)} target="_blank" rel="noreferrer">ko‘rish</a>}</td>
                </tr>
              );
            })}</tbody>
          </Table></div>
        </div>
      )}

      <div className="panel">
        <h3>Hamyon tarixi</h3>
        {w.history.length ? (
          <ul className="txlist">
            {w.history.map((h) => {
              const [l, c, I] = TX[h.kind] || TX.admin;
              return (
                <li key={h.id}>
                  <span className={'txicon ' + c}><I size={15} /></span>
                  <div><b>{h.note || l}</b><small>{l} · {fmtDate(h.created_at)}</small></div>
                  <span className={'txamt ' + (h.amount > 0 ? 'plus' : h.amount < 0 ? 'minus' : '')}>{h.amount > 0 ? '+' : ''}{h.amount ? som(h.amount) : 'bepul'}</span>
                </li>
              );
            })}
          </ul>
        ) : <Empty>Hali harakat yo‘q.</Empty>}
      </div>
    </>
  );
}

/* ───────────── Administrator: to‘lovlar ───────────── */
export function PaymentsAdmin({ user, notify }) {
  const [status, setStatus] = useState('pending');
  const [d, reload] = useLoad(() => call('/teacher/topups?status=' + status), [status]);
  const [view, setView] = useState(null);
  const [fix, setFix] = useState({});
  const decide = async (t, approve) => {
    let reason = '';
    if (!approve) { reason = window.prompt('Rad etish sababi (o‘quvchiga ko‘rinadi):', 'Chek topilmadi yoki summa mos emas') || ''; if (!reason) return; }
    try {
      const r = await post(`/teacher/topups/${t.id}/decide`, { approve, reason, amount: fix[t.id] ? Number(fix[t.id]) : undefined });
      notify(r.message); setView(null); reload();
    } catch (e) { notify(e.message, true); }
  };
  const s = d?.summary;
  return (
    <>
      {s && (
        <div className="stats">
          <Stat icon={Clock} tone="orange" label="Tekshirilmagan to‘lovlar" value={s.pending} />
          <Stat icon={ArrowDownLeft} tone="green" label="Shu oy tushum" value={som(s.month_income)} />
          <Stat icon={ArrowUpRight} label="Shu oy imtihonlarga sarflandi" value={som(s.month_spent)} />
        </div>
      )}
      <div className="panel">
        <div className="panelhead">
          <h3>Hamyon to‘ldirish so‘rovlari</h3>
          <div className="seg">
            {[['pending', 'Kutilmoqda'], ['approved', 'Tasdiqlangan'], ['rejected', 'Rad etilgan'], ['all', 'Hammasi']].map(([v, l]) => (
              <button key={v} className={status === v ? 'on' : ''} onClick={() => setStatus(v)}>{l}</button>
            ))}
          </div>
        </div>
        {!d ? <p className="muted">Yuklanmoqda…</p> : d.rows.length ? (
          <div className="tablewrap"><Table className="compact">
            <thead><tr><th>O‘quvchi</th><th>Summa</th><th>Chek</th><th>Sana</th><th>Holat</th><th></th></tr></thead>
            <tbody>{d.rows.map((t) => {
              const [l, c] = TSTATE[t.status] || TSTATE.pending;
              return (
                <tr key={t.id}>
                  <td><b>{t.student_name}</b><br /><small className="muted" translate="no">{t.username}{t.phone && ' · ' + t.phone} · hamyon {som(t.balance)}</small></td>
                  <td className="nowrap"><b>{som(t.amount)}</b>{t.note && <><br /><small className="muted">{t.note}</small></>}</td>
                  <td>{t.receipt_url && <button className="thumbbtn" onClick={() => setView(t)}><img src={mediaUrl(t.receipt_url)} alt="chek" /></button>}</td>
                  <td>{fmtDate(t.created_at)}</td>
                  <td><Badge color={c}>{l}</Badge>{t.decided_by_name && <><br /><small className="muted">{t.decided_by_name}</small></>}{t.reason && <><br /><small className="muted">{t.reason}</small></>}</td>
                  <td className="nowrap">{t.status === 'pending' && <>
                    <button className="primary sm" onClick={() => decide(t, true)}><Check size={14} /> Tasdiqlash</button>{' '}
                    <button className="ghost sm" onClick={() => decide(t, false)}>Rad etish</button>
                  </>}</td>
                </tr>
              );
            })}</tbody>
          </Table></div>
        ) : <Empty>{status === 'pending' ? 'Tekshirilmagan to‘lov yo‘q.' : 'Ro‘yxat bo‘sh.'}</Empty>}
      </div>

      {user.is_dev && <PayoutsAdmin notify={notify} />}
      <PaySettings user={user} notify={notify} />

      {view && (
        <div className="modalbg" onMouseDown={(e) => e.target === e.currentTarget && setView(null)}>
          <div className="modal widemodal receiptmodal">
            <Grip onClose={() => setView(null)} />
            <h2>Chek: {view.student_name}</h2>
            <img src={mediaUrl(view.receipt_url)} alt="chek" />
            <p className="muted">So‘ralgan summa: <b>{som(view.amount)}</b>. Chekdagi summa boshqa bo‘lsa, quyida to‘g‘rilang.</p>
            {view.status === 'pending' && (
              <div className="modalbtns">
                <input type="number" min={1000} step={1000} placeholder={String(view.amount)} value={fix[view.id] || ''}
                  onChange={(e) => setFix({ ...fix, [view.id]: e.target.value })} />
                <button className="ghost" onClick={() => decide(view, false)}>Rad etish</button>
                <button className="primary" onClick={() => decide(view, true)}><Check size={15} /> Tasdiqlash</button>
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}

function PaySettings({ user, notify }) {
  const [d, reload] = useLoad(() => call('/teacher/pay_settings'));
  const [pf, setPf] = useState(null);
  const [cf, setCf] = useState({});
  if (!d) return null;
  const P = pf || d.platform;
  const savePlatform = async () => {
    try { const r = await put('/teacher/pay_settings/platform', { ...P, free_trials: Number(P.free_trials) || 0 }); notify(r.message); setPf(null); reload(); } catch (e) { notify(e.message, true); }
  };
  const saveCenter = async (c) => {
    const v = cf[c.id] || { card: c.pay_card, holder: c.pay_holder, note: c.pay_note };
    try { const r = await put(`/teacher/pay_settings/center/${c.id}`, v); notify(r.message); reload(); } catch (e) { notify(e.message, true); }
  };
  const sinov = async () => {
    try { window.alert((await post('/teacher/payme/sinov')).message); } catch (e) { notify(e.message, true); }
  };
  return (
    <div className="panel">
      <h3>To‘lov sozlamalari</h3>
      {d.payme && <p className="muted">Payme: {{ yoq: 'ulanmagan, serverga PAYME_MERCHANT va PAYME_KEY yoziladi', sinov: 'sinov rejimi, o‘quvchilarga ko‘rinmaydi', ishlayapti: 'ulangan' }[d.payme.state]}. Kassa manzili (Endpoint URL): <b translate="no">{d.payme.endpoint}</b>
        {d.payme.state === 'sinov' && <> <button type="button" className="ghost sm" onClick={sinov}>Sinov buyurtmasi</button></>}</p>}
      {d.editable && (
        <div className="form paysettings">
          <label className="check"><input type="checkbox" checked={!!P.practice_paid} onChange={(e) => setPf({ ...P, practice_paid: e.target.checked })} /> Amaliy testlar pullik (har bir urinish bo‘lim narxida hamyondan yechiladi)</label>
          <div className="row3">
            <label>Yangi o‘quvchiga bepul sinovlar<input type="number" min={0} max={20} value={P.free_trials} onChange={(e) => setPf({ ...P, free_trials: e.target.value })} /></label>
            <label>Platforma kartasi<input value={P.card} placeholder="8600 0000 0000 0000" onChange={(e) => setPf({ ...P, card: e.target.value })} /></label>
            <label>Karta egasi<input value={P.holder} placeholder="ISM FAMILIYA" onChange={(e) => setPf({ ...P, holder: e.target.value })} /></label>
          </div>
          <label>Izoh (o‘quvchiga ko‘rinadi)<input value={P.note} placeholder="Masalan: o‘tkazmada login yoki telefon raqamingizni yozing" onChange={(e) => setPf({ ...P, note: e.target.value })} /></label>
          <div className="formfoot"><small>Markazning o‘z kartasi kiritilgan bo‘lsa, o‘sha markaz o‘quvchilari markaz kartasini ko‘radi. Payme orqali to‘lov esa hamma markazdan platforma kassasiga tushadi.</small>
            <button className="primary" disabled={!pf} onClick={savePlatform}>Saqlash</button></div>
        </div>
      )}
      {d.centers.length > 0 && (
        <>
          <h4 className="subhead">Markaz kartalari</h4>
          {d.centers.map((c) => {
            const v = cf[c.id] || { card: c.pay_card || '', holder: c.pay_holder || '', note: c.pay_note || '' };
            const set = (k) => (e) => setCf({ ...cf, [c.id]: { ...v, [k]: e.target.value } });
            return (
              <div className="row3 centercard" key={c.id}>
                <label>{c.name} — karta<input value={v.card} placeholder="8600 …" onChange={set('card')} /></label>
                <label>Karta egasi<input value={v.holder} onChange={set('holder')} /></label>
                <label>Izoh<span className="inlinebtn"><input value={v.note} onChange={set('note')} /><button className="ghost sm" onClick={() => saveCenter(c)}>Saqlash</button></span></label>
              </div>
            );
          })}
        </>
      )}
      {!user.is_dev && !d.centers.length && <p className="muted">Markaz topilmadi.</p>}
    </div>
  );
}

/* O‘quvchilar ro‘yxatida: naqd to‘lov yoki tuzatish */
export function BalanceButton({ student, notify, onDone }) {
  const go = async (sign) => {
    const v = window.prompt(`${student.name}: hamyonga ${sign > 0 ? 'qo‘shiladigan (naqd to‘lov)' : 'ayiriladigan'} summa, so‘m`, '10000');
    const n = Number((v || '').replace(/\s/g, ''));
    if (!n) return;
    try { const r = await post(`/teacher/students/${student.id}/balance`, { amount: sign * n, note: sign > 0 ? 'Naqd to‘lov' : 'Tuzatish' }); notify(r.message); onDone(); } catch (e) { notify(e.message, true); }
  };
  return (
    <span className="nowrap balancecell">
      {som(student.balance)}{' '}
      <button className="iconbtn" title="Naqd to‘lov qo‘shish" onClick={() => go(1)}><Plus size={14} /></button>
      <button className="iconbtn" title="Ayirish" onClick={() => go(-1)}><Minus size={14} /></button>
    </span>
  );
}
