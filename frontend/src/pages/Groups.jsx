import React, { useState } from 'react';
import { Download, TrendingDown, TrendingUp } from 'lucide-react';
import { call, download } from '../api';
import { Badge, Bar, Empty, RichText, fmtDate, Table } from '../ui';
import { useLoad } from './Student';

const num = (n) => String(n).replace('.', ',');

function Change({ value }) {
  if (value == null) return <span className="muted">—</span>;
  if (!value) return <span className="muted">0</span>;
  const up = value > 0;
  return <span className={up ? 'chg up' : 'chg down'}>{up ? <TrendingUp size={14} /> : <TrendingDown size={14} />} {up ? '+' : '−'}{num(Math.abs(value))}</span>;
}

const Score = ({ value }) => (value == null ? <span className="muted">topshirmagan</span> : <div className="cellbar">{num(value)}%<Bar value={value} /></div>);

function GroupDetails({ g, low, exp }) {
  const [all, setAll] = useState(false);
  const topics = all ? g.topics : g.topics.slice(0, 8);
  return (
    <>
      <div className="panelhead groupshead">
        <h2>{g.name}</h2>
        <div className="exportbtns">
          <span className="muted small"><Download size={14} /> Natijalarni yuklab olish:</span>
          {[['pdf', 'PDF'], ['xlsx', 'Excel'], ['docx', 'Word']].map(([f, l]) => <button key={f} className="ghost sm" onClick={() => exp(f, g.name)}>{l}</button>)}
        </div>
      </div>
      {!g.subjects.length ? <div className="panel"><Empty>Bu guruh tanlangan davrda imtihon topshirmagan. Davrni kengaytiring yoki o‘quvchilarga mock belgilang.</Empty></div> : (
        <div className="twocol">
          <div className="panel">
            <h3>Fanlar bo‘yicha o‘zlashtirish</h3>
            {g.subjects.map((s) => (
              <div className="kindrow" key={s.subject}><span>{s.subject} <small className="muted">({s.answers} javob)</small></span><Bar value={s.percent} /><b>{num(s.percent)}%</b></div>
            ))}
            {g.hard.length > 0 && <>
              <h3 className="mt">Guruh eng ko‘p xato qilgan savollar</h3>
              {g.hard.map((q) => (
                <div className="hardq" key={q.id}><b>{num(q.percent)}%</b><div><RichText as="p" text={q.prompt} /><small className="muted">{q.subject}{q.topic && `, ${q.topic}`}. {q.answers} marta javob berilgan</small></div></div>
              ))}
            </>}
          </div>
          <div className="panel">
            <h3>Qayta o‘tish kerak bo‘lgan mavzular</h3>
            <p className="muted small">Eng past natijadan boshlab. Kamida 3 ta javob berilgan mavzular.</p>
            {topics.map((t) => (
              <div className="kindrow" key={t.subject + t.topic}><span>{t.topic}<br /><small className="muted">{t.subject}{t.section && t.section !== t.subject && t.section !== t.topic && `, ${t.section}`}</small></span><Bar value={t.percent} /><b>{num(t.percent)}%</b></div>
            ))}
            {!topics.length && <Empty>Mavzu bo‘yicha xulosa uchun javoblar hali kam.</Empty>}
            {g.topics.length > 8 && <button className="link" onClick={() => setAll(!all)}>{all ? 'Kamroq ko‘rsatish' : `Barcha mavzular (${g.topics.length})`}</button>}
          </div>
        </div>
      )}
      <div className="panel">
        <h3>O‘quvchilar</h3>
        <div className="tablewrap">
          <Table>
            <thead><tr><th>O‘rin</th><th>O‘quvchi</th><th>O‘rtacha</th><th>Oldingisiga nisbatan</th><th>Imtihonlar</th><th>Oynadan chiqish</th><th>Oxirgi imtihon</th></tr></thead>
            <tbody>
              {g.students.map((s, i) => (
                <tr key={s.id}>
                  <td>{s.avg == null ? '—' : i + 1}</td>
                  <td><b>{s.name}</b>{s.avg != null && s.avg < low && <> <Badge color="red">yordam kerak</Badge></>}<br /><small className="muted" translate="no">{s.username}</small></td>
                  <td><Score value={s.avg} /></td><td><Change value={s.change} /></td><td>{s.attempts}</td><td>{s.leaves || '—'}</td><td>{fmtDate(s.last)}</td>
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
      </div>
    </>
  );
}

export function GroupsPage({ nav, notify }) {
  const [f, setF] = useState({ kind: '', mock_id: '', days: '90' });
  const [group, setGroup] = useState('');
  const [mocks] = useLoad(() => call('/mocks'));
  const qs = (extra) => new URLSearchParams(Object.entries({ ...f, ...extra }).filter(([, v]) => v)).toString();
  const [d, , err] = useLoad(() => call('/teacher/groups?' + qs({ group })), [f.kind, f.mock_id, f.days, group]);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  // fayl tanlangan tur va mock bo‘yicha, guruhning barcha davrdagi natijalari bilan chiqadi
  const exp = (fmt, name) => download(`/teacher/results/export?fmt=${fmt}&` + new URLSearchParams(Object.entries({ kind: f.kind, mock_id: f.mock_id, group: name }).filter(([, v]) => v)), `${name}.${fmt}`).catch((e) => notify(e.message, true));
  const named = d?.groups.some((g) => !g.name.startsWith('Guruhsiz'));

  if (err) return <p className="error">{err}</p>;
  return (
    <>
      <div className="filters">
        <select value={f.days} onChange={set('days')} aria-label="Davr">
          <option value="30">Oxirgi 30 kun</option><option value="90">Oxirgi 3 oy</option><option value="365">Oxirgi 1 yil</option><option value="0">Barcha vaqt</option>
        </select>
        <select value={f.kind} onChange={set('kind')} aria-label="Imtihon turi">
          <option value="">Barcha turlar</option><option value="dtm">DTM</option><option value="subject">Fan mock</option><option value="ielts">IELTS</option><option value="cefr">Multilevel</option><option value="daraja">Goethe / HSK</option>
        </select>
        <select value={f.mock_id} onChange={set('mock_id')} aria-label="Mock">
          <option value="">Barcha imtihonlar</option>
          {(mocks || []).map((m) => <option key={m.id} value={m.id}>{m.title}</option>)}
        </select>
      </div>
      {!d ? <p className="muted">Yuklanmoqda…</p> : <>
        {!named && d.groups.length > 0 && (
          <div className="pendingbox">Hali guruh yo‘q. «O‘quvchilar» sahifasida har bir o‘quvchining guruhini yozing (masalan 11-A), tahlil shu yerda paydo bo‘ladi. <button className="link" onClick={() => nav('t_students')}>O‘quvchilarga o‘tish</button></div>
        )}
        <div className="panel">
          <h3>Guruhlar</h3>
          {d.groups.length > 0 && <p className="muted small">Batafsil tahlil uchun guruh nomini bosing.</p>}
          {d.groups.length ? (
            <div className="tablewrap">
              <Table>
                <thead><tr><th>Guruh</th><th>O‘quvchi</th><th>Imtihon topshirgan</th><th>O‘rtacha</th><th>Oldingisiga nisbatan</th><th>{d.low_limit}% dan past</th></tr></thead>
                <tbody>
                  {d.groups.map((g) => (
                    <tr key={g.name} className={g.name === group ? 'toprow' : ''}>
                      <td><button className="link" aria-pressed={g.name === group} onClick={() => setGroup(g.name)}>{g.name}</button></td><td>{g.students}</td><td>{g.active} kishi, {g.attempts} imtihon</td><td><Score value={g.avg} /></td>
                      <td><Change value={g.change} /></td><td>{g.low ? <Badge color="red">{g.low} kishi</Badge> : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </div>
          ) : <Empty>O‘quvchi yo‘q.</Empty>}
        </div>
        {d.selected && <GroupDetails key={d.selected.name} g={d.selected} low={d.low_limit} exp={exp} />}
      </>}
    </>
  );
}
