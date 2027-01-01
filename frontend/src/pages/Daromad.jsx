import React, { useState } from 'react';
import { ArrowDownLeft, Check, Clock, Copy, CreditCard, Wallet } from 'lucide-react';
import { call, post } from '../api';
import { Badge, Empty, Stat, Table, fmtDate } from '../ui';
import { useLoad } from './Student';
import { som } from './Wallet';

const STATE = { pending: ['Kutilmoqda', 'amber'], paid: ['O‘tkazildi', 'green'], rejected: ['Rad etildi', 'red'] };
const cardNo = (s) => s.replace(/(\d{4})(?=\d)/g, '$1 ');

/* Ustoz: pullik testlardan tushgan pul va uni kartaga chiqarish */
export function DaromadPage({ nav, notify }) {
  const [d, reload] = useLoad(() => call('/teacher/earnings'));
  const [f, setF] = useState(null);
  const [busy, setBusy] = useState(false);
  if (!d) return <p className="muted">Yuklanmoqda…</p>;
  const last = d.payouts[0] || {};
  const v = f || { amount: Math.max(0, d.balance), card: last.card || '', holder: last.holder || '' };
  const set = (k) => (e) => setF({ ...v, [k]: e.target.value });
  const waits = last.status === 'pending';
  const ask = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { notify((await post('/teacher/payouts', { ...v, amount: Number(v.amount) })).message); setF(null); reload(); } catch (er) { notify(er.message, true); }
    setBusy(false);
  };
  return (
    <>
      <div className="stats">
        <Stat icon={Wallet} tone="green" label="Hozir chiqarsa bo‘ladi" value={som(d.balance)} />
        <Stat icon={Clock} tone="orange" label="O‘quvchi topshirgach tushadi" value={som(d.waiting)} />
        <Stat icon={ArrowDownLeft} label="So‘ralgan va o‘tkazilgan" value={som(d.out)} />
      </div>
      <form className="panel form" onSubmit={ask}>
        <h3><CreditCard size={18} /> Kartaga chiqarish</h3>
        {waits ? <p className="muted">{som(last.amount)} so‘rovingiz ko‘rib chiqilmoqda. Administrator o‘tkazgach, shu yerda va botda ko‘rinadi.</p>
          : d.balance < d.min ? <p className="muted">Chiqarish {som(d.min)}dan boshlanadi.</p> : (
            <>
              <div className="row3">
                <label>Summa, so‘m<input type="number" required min={d.min} max={d.balance} value={v.amount} onChange={set('amount')} /></label>
                <label>Karta raqami<input required inputMode="numeric" autoComplete="off" maxLength={23} value={v.card} placeholder="8600 0000 0000 0000" onChange={set('card')} /></label>
                <label>Karta egasi<input required minLength={3} maxLength={80} autoComplete="off" value={v.holder} placeholder="ISM FAMILIYA" onChange={set('holder')} /></label>
              </div>
              <div className="formfoot"><small>Pulni administrator o‘tkazadi. Karta raqamini ikki marta tekshiring.</small><button className="primary" disabled={busy}>{busy ? 'Yuborilmoqda…' : 'Pulni chiqarish'}</button></div>
            </>
          )}
      </form>
      <div className="panel">
        <div className="panelhead"><h3>Pullik testlarim</h3><button type="button" className="ghost sm" onClick={() => nav('t_keys')}>Testga narx qo‘yish</button></div>
        <p className="muted">Har sotuvdan {d.share}% sizga, {100 - d.share}% platformaga. Ulush o‘quvchi testni topshirgach hisobingizga o‘tadi. Testni yopsangiz, sotib olib hali topshirmaganlarga puli qaytadi.</p>
        {d.tests.length ? (
          <div className="tablewrap"><Table className="compact">
            <thead><tr><th>Test</th><th>Narxi</th><th>Sotildi</th><th>Sizning ulushingiz</th></tr></thead>
            <tbody>{d.tests.map((t) => <tr key={t.code}><td><b>{t.title}</b><br /><small className="muted" translate="no">{t.code}</small></td><td>{t.price ? som(t.price) : 'Bepul'}</td><td>{t.n}</td><td><b>{som(t.share)}</b></td></tr>)}</tbody>
          </Table></div>
        ) : <Empty>Hali pullik test yo‘q. «Test yaratish» bo‘limida testning qalamchasini bosib, narx qo‘ying.</Empty>}
      </div>
      {d.payouts.length > 0 && (
        <div className="panel">
          <h3>Chiqarish tarixi</h3>
          <div className="tablewrap"><Table className="compact">
            <thead><tr><th>Sana</th><th>Summa</th><th>Karta</th><th>Holat</th></tr></thead>
            <tbody>{d.payouts.map((p) => <tr key={p.id}><td>{fmtDate(p.at)}</td><td><b>{som(p.amount)}</b></td><td>*{p.card.slice(-4)}</td>
              <td><Badge color={STATE[p.status][1]}>{STATE[p.status][0]}</Badge>{p.reason && <><br /><small className="muted">{p.reason}</small></>}</td></tr>)}</tbody>
          </Table></div>
        </div>
      )}
    </>
  );
}

/* Platforma egasi: ustozlarning pul chiqarish so‘rovlari */
export function PayoutsAdmin({ notify }) {
  const [rows, reload] = useLoad(() => call('/teacher/payouts'));
  const decide = async (p, paid) => {
    let reason = '';
    if (paid ? !window.confirm(`${som(p.amount)} ${cardNo(p.card)} kartaga o‘tkazib bo‘ldingizmi?`) : !(reason = window.prompt('Rad etish sababi (ustozga ko‘rinadi):', 'Karta raqami xato') || '')) return;
    try { notify((await post(`/teacher/payouts/${p.id}`, { paid, reason })).message); } catch (e) { notify(e.message, true); }
    reload();
  };
  const copy = async (p) => { try { await navigator.clipboard.writeText(p.card); notify('Karta raqami nusxalandi'); } catch { /* */ } };
  if (!rows?.length) return null;
  return (
    <div className="panel">
      <h3>Ustozlarning pul chiqarish so‘rovlari</h3>
      <p className="muted">Avval pulni o‘z bank ilovangizdan o‘tkazing, so‘ng «O‘tkazdim»ni bosing. Sayt o‘zi pul yubormaydi.</p>
      <div className="tablewrap"><Table className="compact">
        <thead><tr><th>Ustoz</th><th>Summa</th><th>Karta</th><th>Holat</th></tr></thead>
        <tbody>{rows.map((p) => (
          <tr key={p.id}>
            <td><b>{p.name || 'O‘chirilgan'}</b><br /><small className="muted" translate="no">{p.username} {p.phone}</small></td>
            <td className="nowrap"><b>{som(p.amount)}</b><br /><small className="muted">{fmtDate(p.at, false)}</small></td>
            <td className="nowrap"><span translate="no">{cardNo(p.card)}</span> <button type="button" className="iconbtn" title="Nusxalash" onClick={() => copy(p)}><Copy size={14} /></button><br /><small className="muted" translate="no">{p.holder}</small></td>
            <td>{p.status === 'pending' ? <><button className="primary sm nowrap" onClick={() => decide(p, true)}><Check size={14} /> O‘tkazdim</button>{' '}<button className="ghost sm nowrap" onClick={() => decide(p, false)}>Rad etish</button></>
              : <><Badge color={STATE[p.status][1]}>{STATE[p.status][0]}</Badge>{p.reason && <><br /><small className="muted">{p.reason}</small></>}</>}</td>
          </tr>
        ))}</tbody>
      </Table></div>
    </div>
  );
}
