import React, { useEffect, useState } from 'react';
import { Database, HardDrive, ShieldCheck, Users, Download, AlertTriangle } from 'lucide-react';
import { call, post, download } from '../api';
import { Badge, Empty, Stat, fmtDate, Table } from '../ui';

const ACTIONS = {
  'topup.approve': 'To‘lov tasdiqlandi', 'topup.reject': 'To‘lov rad etildi', 'wallet.adjust': 'Hamyon o‘zgartirildi',
  'staff.create': 'Xodim qo‘shildi', 'staff.delete': 'Xodim o‘chirildi', 'staff.password_reset': 'Xodimga yangi parol berildi',
  'center.create': 'Markaz ochildi', 'center.delete': 'Markaz o‘chirildi', 'pay.settings': 'To‘lov sozlamalari o‘zgardi',
  'pay.center_card': 'Markaz kartasi o‘zgardi', 'db.backup': 'Zaxira nusxa olindi', 'db.download': 'Zaxira nusxa yuklab olindi',
  'mock.create': 'Mock yaratildi', 'mock.update': 'Mock o‘zgartirildi', 'mock.delete': 'Mock o‘chirildi', 'mock.paid': 'Mock to‘lovi belgilandi',
  'price.sections': 'Bo‘lim narxlari o‘zgardi', 'price.plan': 'Tarif o‘zgardi', 'student.center': 'O‘quvchi markazi o‘zgardi', 'student.delete': 'O‘quvchi o‘chirildi',
  'ai.limit': 'Gemini chegarasi o‘zgardi', 'questions.delete_source': 'Savollar to‘plami o‘chirildi',
};
const SOURCES = { '': 'Belgisiz havola', duel: 'Do‘sti chorlagan', yt: 'YouTube', tg: 'Telegram guruh', ig: 'Instagram', tt: 'TikTok' };
const size = (n) => (n > 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.round(n / 1024)} KB`);
const backupDate = (name) => name.replace(/^dtm_(\d{4})(\d\d)(\d\d)_(\d\d)(\d\d).*$/, '$3.$2.$1 $4:$5');

function DevStatus({ notify }) {
  const [s, setS] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = () => call('/admin/system').then(setS).catch((e) => notify(e.message, true));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!s) return <p className="muted">Yuklanmoqda…</p>;
  const backup = async () => {
    setBusy(true);
    try { const r = await post('/admin/backup'); notify(r.message); await load(); } catch (e) { notify(e.message, true); }
    setBusy(false);
  };
  const b = s.bot_people;
  const warnings = [
    s.production && !s.on_volume && 'Baza doimiy diskda (/data) emas: serverni yangilaganda ma’lumotlar yo‘qolishi mumkin. Railway’da volume va DTM_DB ni tekshiring.',
    s.production && s.demo_accounts && 'Demo akkauntlar yoqiq. Railway’da ADMIN_PASSWORD o‘rnating, so‘ng DEMO_ACCOUNTS=0 qiling.',
    s.production && !s.admin_password_env && 'ADMIN_PASSWORD o‘rnatilmagan: bosh admin paroli bazadagi parolga bog‘liq.',
  ].filter(Boolean);
  return (
    <>
      {warnings.map((w) => <div className="notice err" key={w}><span><AlertTriangle size={15} /> {w}</span></div>)}
      <div className="stats">
        <Stat icon={Database} label="Baza hajmi" value={size(s.db_size)} hint={s.on_volume ? 'doimiy diskda' : 'lokal disk'} />
        <Stat icon={HardDrive} tone="green" label="Zaxira nusxalar" value={s.backups.length} hint={s.backups[0] ? 'oxirgisi ' + backupDate(s.backups[0].name) : 'hali yo‘q'} />
        <Stat icon={Users} tone="amber" label="Foydalanuvchilar" value={s.counts.users} hint={`${s.sessions} ta ochiq sessiya`} />
        <Stat icon={ShieldCheck} tone="green" label="Demo akkauntlar" value={s.demo_accounts ? 'Yoqiq' : 'O‘chiq'} />
      </div>
      <div className="panel">
        <h3>Haqiqiy odamlar</h3>
        <p className="muted">Demo va sinov akkauntlari hisoblanmaydi. Botdagi son: botga yozganlar va Telegram’i ulanganlar.</p>
        <div className="tablewrap"><Table className="compact"><thead><tr><th></th><th>Jami</th><th>Bugun kirgan</th><th>Bugun yangi</th></tr></thead><tbody>
          <tr><td>Sayt, o‘quvchilar</td><td>{s.people.web}</td><td>{s.people.web_today}</td><td>{s.people.web_new}</td></tr>
          <tr><td>Telegram bot</td><td>{s.people.bot_all}</td><td>{s.people.bot_today}</td><td>{s.people.bot_new}</td></tr>
        </tbody></Table></div>
      </div>
      <div className="panel">
        <h3>Telegram bot: kirgan, chiqqan, faol</h3>
        <p className="muted">Botga jami <b>{b.all}</b> kishi kirgan: <b>{b.now}</b> kishi hozir botda, <b>{b.left_all}</b> kishi botni bloklagan. Nofaol: 7 kundan beri kirmagan <b>{b.idle[0]}</b>, 30 kundan beri <b>{b.idle[1]}</b> kishi. {b.sub + b.unsub > 0
          ? <>Asosiy kanalga obuna: <b>{b.sub}</b>, obuna emas: <b>{b.unsub}</b>.</> : 'Kanal obunasi hali tekshirilmagan.'} Bot hammani kuniga bir marta o‘zi tekshiradi{b.checked && <>, oxirgisi {fmtDate(b.checked)}</>}.</p>
        <div className="tablewrap"><Table className="compact"><thead><tr><th></th><th>Bugun</th><th>7 kunda</th><th>30 kunda</th></tr></thead><tbody>
          {[['Yangi kirgan', b.new], ['Faol', b.active], ['Chiqib ketgan', b.left]].map(([name, v]) => <tr key={name}><td>{name}</td>{v.map((n, i) => <td key={i}>{n}</td>)}</tr>)}
        </tbody></Table></div>
      </div>
      <div className="panel">
        <h3>O‘quvchilar qayerdan kelgan</h3>
        <p className="muted">Manbani bilish uchun bot havolasiga belgi qo‘shing: <code>t.me/bot_nomi?start=s_yt</code> (YouTube), <code>s_tg</code> (Telegram), <code>s_ig</code> (Instagram), <code>s_tt</code> (TikTok).</p>
        <div className="tablewrap"><Table className="compact"><thead><tr><th>Manba</th><th>Ro‘yxatdan o‘tgan</th><th>Test yakunlagan</th></tr></thead><tbody>
          {s.sources.map((r) => <tr key={r.source}><td>{SOURCES[r.source] || r.source}</td><td>{r.users}</td><td>{r.active}</td></tr>)}
        </tbody></Table></div>
      </div>
      <div className="panel">
        <div className="panelhead"><h3>Zaxira nusxalar</h3><button className="primary sm" disabled={busy} onClick={backup}>{busy ? 'Olinmoqda…' : 'Hozir nusxa olish'}</button></div>
        <p className="muted">Baza fayli: <code>{s.db_path}</code>. Server har ishga tushganda va har kuni o‘zi nusxa oladi. Nusxada barcha o‘quvchilar ma’lumoti bor, uni begona odamga bermang.</p>
        {s.backups.length ? (
          <div className="tablewrap"><Table className="compact"><thead><tr><th>Sana</th><th>Hajmi</th><th></th></tr></thead><tbody>
            {s.backups.map((b) => (
              <tr key={b.name}><td>{backupDate(b.name)}</td><td>{size(b.size)}</td>
                <td className="nowrap"><button className="ghost sm" onClick={() => download('/admin/backup/' + b.name, b.name).catch((e) => notify(e.message, true))}><Download size={14} /> Yuklab olish</button></td></tr>
            ))}
          </tbody></Table></div>
        ) : <Empty>Hali zaxira nusxa yo‘q.</Empty>}
      </div>
    </>
  );
}

export function SystemPage({ user, notify }) {
  const [a, setA] = useState(null);
  useEffect(() => { call('/admin/audit').then(setA).catch((e) => notify(e.message, true)); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      {user.is_dev && <DevStatus notify={notify} />}
      <div className="panel">
        <h3>Muhim harakatlar tarixi</h3>
        {!a ? <p className="muted">Yuklanmoqda…</p> : a.rows.length ? (
          <div className="tablewrap"><Table>
            <thead><tr><th>Vaqt</th><th>Kim</th><th>Harakat</th><th>Tafsilot</th></tr></thead>
            <tbody>{a.rows.map((r) => (
              <tr key={r.id}><td className="nowrap">{fmtDate(r.created_at)}</td><td>{r.user_name || 'o‘chirilgan xodim'}</td>
                <td>{ACTIONS[r.action] || r.action}</td><td><small className="muted">{r.detail || r.target}</small></td></tr>
            ))}</tbody>
          </Table></div>
        ) : <Empty>Hali yozuv yo‘q. To‘lov tasdiqlash, xodim qo‘shish kabi harakatlar shu yerda ko‘rinadi.</Empty>}
      </div>
      {user.is_dev && a?.logins?.length > 0 && (
        <div className="panel">
          <h3>Oxirgi kirish urinishlari</h3>
          <div className="tablewrap"><Table className="compact">
            <thead><tr><th>Vaqt</th><th>Login</th><th>IP manzil</th><th>Holat</th></tr></thead>
            <tbody>{a.logins.map((l, i) => (
              <tr key={i}><td className="nowrap">{fmtDate(l.created_at)}</td><td translate="no">{l.username}</td><td>{l.ip}</td>
                <td>{l.ok ? <Badge color="green">Kirdi</Badge> : <Badge color="red">{l.reason === 'limit' ? 'Vaqtincha bloklandi' : l.reason === 'no_user' ? 'Bunday login yo‘q' : 'Parol xato'}</Badge>}</td></tr>
            ))}</tbody>
          </Table></div>
        </div>
      )}
    </>
  );
}
