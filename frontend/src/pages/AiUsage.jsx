import React, { useEffect, useState } from 'react';
import { AlertTriangle } from 'lucide-react';
import { call, post } from '../api';
import { Bar } from '../ui';

const AI_REFRESH_MS = 30_000;

function AiRow({ r, notify, reload }) {
  const [limit, setLimit] = useState('');
  const save = async (e) => {
    e.preventDefault();
    try { const x = await post('/admin/ai/limit', { model: r.model, limit: Number(limit) }); notify(x.message); reload(); } catch (err) { notify(err.message, true); }
  };
  return (
    <div className="airow">
      <div><b>{r.name}</b><small className="muted">{r.model}</small></div>
      {r.left === null ? (
        <form onSubmit={save}>
          <span>{r.used} so‘rov</span>
          <input type="number" min="1" required placeholder="Kunlik chegara" aria-label={`${r.name}: kunlik chegara`} value={limit} onChange={(e) => setLimit(e.target.value)} />
          <button className="ghost sm">Saqlash</button>
        </form>
      ) : (
        <div className="aileft">
          <Bar value={r.left} />
          <b>{r.left}% qoldi</b><small className="muted">{r.used} / {r.limit} so‘rov</small>
        </div>
      )}
    </div>
  );
}

export function AiUsage({ notify }) {
  const [a, setA] = useState(null);
  const load = () => call('/admin/ai').then(setA).catch((e) => notify(e.message, true));
  useEffect(() => { load(); const id = setInterval(load, AI_REFRESH_MS); return () => clearInterval(id); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!a?.enabled) return null;
  const low = a.rows.filter((r) => r.left !== null && r.left <= 20);
  const refused = a.live?.refused_at > Date.now() - 3600_000;
  return (
    <>
      {low.length > 0 && <div className="notice err"><span><AlertTriangle size={15} /> Gemini API tugayapti: {low.map((r) => `${r.name} — ${r.left}% qoldi`).join(', ')}.</span></div>}
      {refused && <div className="notice err"><span><AlertTriangle size={15} /> Oxirgi bir soatda ovozli ustoz kimgadir ochilmadi: Google chegarasi to‘lgan. Bu tez-tez chiqsa, pullik tarif kerak.</span></div>}
      <div className="panel">
        <div className="panelhead"><h3>Gemini API: qancha qoldi</h3>
          <a className="ghost sm" href="https://aistudio.google.com/rate-limit" target="_blank" rel="noreferrer">Google hisobi</a></div>
        {!a.fresh && <p className="muted">Ovoz serveri hozir javob bermadi, oxirgi saqlangan son ko‘rsatilyapti.</p>}
        {a.live && <div className="airow">
          <div><b>Hozirgi suhbatlar: {a.live.talks} ta</b><small className="muted">shu daqiqadagi yuklama</small></div>
          <div className="aileft"><Bar value={a.live.left} />
            <b>{a.live.left}% bo‘sh</b><small className="muted">har daqiqa yangilanadi</small></div>
        </div>}
        {a.rows.map((r) => <AiRow key={r.model} r={r} notify={notify} reload={load} />)}
        <p className="muted">Kunlik son Tinch okeani vaqti bilan yarim tunda (Toshkentda 12:00–13:00 da) noldan boshlanadi. Chegara tugaganda uni Google o‘zi aytadi va shu yerda chiqadi. Oldinroq bilish uchun “Google hisobi” sahifasidagi RPD sonini kiriting.</p>
      </div>
    </>
  );
}
