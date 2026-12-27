import React from 'react';
import { ArrowUpRight } from 'lucide-react';
import { call } from '../api';
import { Empty, fmtDate } from '../ui';
import { useLoad } from './Student';
import { Sanalar } from './Sanalar';

/* Rasmiy yangiliklar (agentlik va vazirlik kanallari): sarlavha bosilsa, manbaning o‘zi ochiladi */
function NewsList({ rows }) {
  return (
    <div className="news">
      {rows.map((n) => (
        <a key={n.id} href={n.url} target="_blank" rel="noreferrer">
          <span><small>{fmtDate(n.at, false)} · {n.source}</small><b>{n.title}</b>{n.anons && <span>{n.anons}</span>}</span>
          <ArrowUpRight size={18} />
        </a>
      ))}
    </div>
  );
}

export function NewsPage() {
  return <><Sanalar all /><Xabarlar /></>;
}

function Xabarlar() {
  const [rows, , err] = useLoad(() => call('/news'));
  if (err) return <p className="error">{err}</p>;
  if (!rows) return <p className="muted">Yuklanmoqda…</p>;
  if (!rows.length) return <Empty>Yangiliklar hali yuklanmadi. Birozdan keyin qayta kiring.</Empty>;
  return (
    <>
      <h3 className="secthead">Rasmiy xabarlar</h3>
      <p className="muted">DTM, milliy sertifikat, qabul va ta’limga oid rasmiy xabarlar. Bosilsa, to‘liq matni rasmiy Telegram kanalda ochiladi.</p>
      <div className="panel"><NewsList rows={rows} /></div>
    </>
  );
}

/* Bosh sahifadagi oxirgi uchta yangilik: o‘quvchida ham, o‘qituvchida ham */
export function NewsBlock({ nav }) {
  const [rows] = useLoad(() => call('/news').catch(() => []));
  if (!rows?.length) return null;
  return (
    <div className="panel">
      <div className="panelhead"><h3>DTM va ta’lim yangiliklari</h3><button className="link" onClick={() => nav('news')}>Barchasi</button></div>
      <NewsList rows={rows.slice(0, 3)} />
    </div>
  );
}
