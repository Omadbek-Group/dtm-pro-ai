import React from 'react';
import { call } from '../api';
import { useLoad } from './Student';

function Sana({ r }) {
  return (
    <a className={'sana ' + r.reg} href={r.url} target="_blank" rel="noreferrer">
      <span className="sanakun">{r.days > 0 ? <><b>{r.days}</b> kun {r.until}</> : r.until}</span>
      <strong>{r.title}</strong>
      {r.when && <span>Imtihon: {r.when}</span>}
      <span className="sanareg">{r.reg_text}</span>
      {r.note && <small>{r.note}</small>}
    </a>
  );
}

/* Rasmiy imtihon sanalari. Bosh sahifada foydalanuvchi fanlariniki, all bilan («Yangiliklar») hammasi */
export function Sanalar({ nav, all }) {
  const [d] = useLoad(() => call('/dates').catch(() => null));
  const rows = d?.rows.filter((r) => all || r.mine).slice(0, all ? undefined : 3) || [];
  if (!rows.length) return null;
  return (
    <section className="sanalar">
      <div className="panelhead"><h3>Imtihongacha necha kun qoldi?</h3>{!all && <button className="link" onClick={() => nav('news')}>Barcha sanalar</button>}</div>
      <div className="sanagrid">{rows.map((r) => <Sana key={r.title} r={r} />)}</div>
      {all && (
        <>
          <div className="panel">
            <h3>Sanasi hali e’lon qilinmagan</h3>
            {d.waiting.map((w) => <p key={w.title}><b>{w.title}.</b> {w.note} (<a href={w.url} target="_blank" rel="noreferrer">manba</a>).</p>)}
          </div>
          <p className="muted small">Sanalar Bilim va malakalarni baholash agentligi e’lonlaridan olingan. Ular o‘zgarishi mumkin, aniq kun imtihon oldidan e’lon qilinadi. Ro‘yxatdan o‘tish: <a href="https://my.gov.uz" target="_blank" rel="noreferrer">my.gov.uz</a>.</p>
        </>
      )}
    </section>
  );
}
