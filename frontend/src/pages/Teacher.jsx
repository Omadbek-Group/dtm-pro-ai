import React, { useState } from 'react';
import { AiUsage } from './AiUsage';
import {
  Users, ClipboardCheck, PenLine, Pencil, Wallet, Download, Plus, Trash2, Search, Database, Activity, Check, FileUp, ArrowUpRight,
} from 'lucide-react';
import { call, post, put, del, download } from '../api';
import { Badge, Bar, Empty, Stat, fmtDate, fmtMoney, Grip, langLevel, levelTone, KIND, STATE, RichText, PartPick, ml75, Sheet, Table } from '../ui';
import { BalanceButton } from './Wallet';
import { isLang } from './Admission';
import { PURPOSES } from './Goal';
import { NewsBlock } from './Yangilik';
import { TaklifBlock } from './Taklif';
import { useLoad, RankingModal, PairSelect } from './Student';
import { ImportPanel, RaschButtons } from './TeacherExtra';
import { uploadPhoto } from './English';
import { speller } from '../alifbo';
import { AutoEstimate, PassagesAdmin, WritingFiles } from './English';

const num = (n) => (n == null ? '—' : String(n).replace('.', ','));

export function TeacherHome({ nav, user, notify }) {
  const [s] = useLoad(() => call('/teacher/stats'));
  if (!s) return <p className="muted">Yuklanmoqda…</p>;
  const kinds = Object.values(s.by_kind);
  const total = kinds.reduce((a, k) => a + k.count, 0);
  const mean = Math.round(kinds.reduce((a, k) => a + k.avg * k.count, 0) / total);
  return (
    <>
      {user.is_dev && <TaklifBlock nav={nav} />}
      {total > 0 && <Sheet text={mean + '%'} label="O‘quvchilaringizning barcha imtihonlardagi o‘rtacha natijasi" value={total + ' ta imtihon'} />}
      <div className="stats">
        <Stat icon={Users} label="O‘quvchilar" value={s.students} />
        <Stat icon={ClipboardCheck} tone="green" label="Topshirilgan imtihonlar" value={s.attempts} hint={`${s.in_progress} ta hozir yechilmoqda`} />
        <Stat icon={PenLine} tone="orange" label="Tekshirilmagan yozma ishlar" value={s.pending_writings} />
        {user.is_admin
          ? <Stat icon={Wallet} tone="amber" label="To‘lovi tasdiqlanmagan" value={s.unpaid} />
          : <Stat icon={Database} tone="amber" label={`${user.subject} savollari`} value={s.questions} />}
      </div>
      <button className="tezcall" onClick={() => nav('t_keys')}>
        <FileUp size={26} /><span><b>Bir daqiqada test tuzing</b><small>Fayl yoki rasm tashlang, 10, 20 yoki 30 savol tanlang. Javoblarini sayt topadi, siz tasdiqlaysiz.</small></span><ArrowUpRight size={20} />
      </button>
      {user.is_dev && <AiUsage notify={notify} />}
      <NewsBlock nav={nav} />
      <div className="twocol">
        <div className="panel">
          <h3>Imtihon turlari bo‘yicha o‘rtacha</h3>
          {Object.keys(s.by_kind).length ? Object.entries(s.by_kind).map(([k, v]) => (
            <div className="kindrow" key={k}>
              <span>{KIND[k]?.label || k} <small className="muted">({v.count} ta)</small></span>
              <Bar value={v.avg} /><b>{v.avg}%</b>
            </div>
          )) : <Empty>Hali natija yo‘q.</Empty>}
          <h3 className="mt">Fanlar kesimida (zaif fanlar yuqorida)</h3>
          {s.subjects.length ? s.subjects.map((x) => (
            <div className="kindrow" key={x.subject}>
              <span>{x.subject}</span><Bar value={x.percent} /><b>{x.percent}%</b>
            </div>
          )) : <Empty>Ma’lumot yo‘q.</Empty>}
        </div>
        <div className="panel">
          <div className="panelhead"><h3>Eng yaxshi o‘quvchilar</h3><button className="link" onClick={() => nav('t_results')}>Barcha natijalar</button></div>
          {s.top.length ? (
            <Table className="compact">
              <tbody>
                {s.top.map((t, i) => (
                  <tr key={t.name + i}><td><b>{i + 1}</b></td><td>{t.name}<br /><small className="muted">{t.group_name || '—'}</small></td><td>{t.n} ta</td><td><b>{t.avg}%</b></td></tr>
                ))}
              </tbody>
            </Table>
          ) : <Empty>Hali natija yo‘q.</Empty>}
          <div className="quick">
            <button className="ghost" onClick={() => nav('t_live')}><Activity size={15} /> Jonli kuzatuv ({s.in_progress})</button>
            <button className="ghost" onClick={() => nav('t_mocks')}><Plus size={15} /> Yangi mock</button>
            <button className="ghost" onClick={() => nav('t_writings')}><PenLine size={15} /> Yozma ishlarni tekshirish</button>
            <button className="ghost" onClick={() => nav('t_questions')}><Database size={15} /> Savollar bazasi ({s.questions})</button>
          </div>
        </div>
      </div>
    </>
  );
}

const PAGE = 200;

export function TeacherResults({ openAttempt, notify }) {
  const [kind, setKind] = useState('');
  const [mockId, setMockId] = useState('');
  const [q, setQ] = useState('');
  const [sort, setSort] = useState('rank');
  const [more, setMore] = useState(false);
  const qs = () => new URLSearchParams(Object.entries({ kind, mock_id: mockId, q, sort }).filter(([, v]) => v)).toString();
  const [rows, reload, , setRows] = useLoad(() => call(`/teacher/results?limit=${PAGE}&` + qs()).then((x) => { setMore(x.length === PAGE); return x; }), [kind, mockId, sort]);
  const loadMore = () => call(`/teacher/results?limit=${PAGE}&offset=${rows.length}&` + qs()).then((x) => { setMore(x.length === PAGE); setRows([...rows, ...x]); }).catch((e) => notify(e.message, true));
  const exp = (fmt) => download(`/teacher/results/export?fmt=${fmt}&` + qs(), `natijalar.${fmt}`).catch((e) => notify(e.message, true));
  const n = rows?.length || 0;
  const lastRank = n ? rows[n - 1].rank || n : 0;
  const [mocks] = useLoad(() => call('/mocks'));
  const [open, setOpen] = useState(null);

  return (
    <>
      <div className="filters">
        <select value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="">Barcha turlar</option><option value="dtm">DTM mock</option><option value="ielts">IELTS</option><option value="cefr">Multilevel</option><option value="daraja">Goethe / HSK / TOPIK</option><option value="sat">SAT</option><option value="subject">Fan mock</option>
        </select>
        <select value={mockId} onChange={(e) => setMockId(e.target.value)}>
          <option value="">Barcha (amaliy + mock)</option>
          {(mocks || []).map((m) => <option key={m.id} value={m.id}>{m.title}</option>)}
        </select>
        <form className="searchbox" onSubmit={(e) => { e.preventDefault(); reload(); }}>
          <Search size={15} /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ism, login yoki guruh…" />
        </form>
        <div className="seg">
          <button className={sort === 'rank' ? 'on' : ''} onClick={() => setSort('rank')}>Reyting</button>
          <button className={sort === 'date' ? 'on' : ''} onClick={() => setSort('date')}>Sana bo‘yicha</button>
        </div>
        <div className="exportbtns">
          <span className="muted small"><Download size={14} /> Yuklab olish:</span>
          <button className="ghost sm" onClick={() => exp('pdf')}>PDF</button>
          <button className="ghost sm" onClick={() => exp('xlsx')}>Excel</button>
          <button className="ghost sm" onClick={() => exp('docx')}>Word</button>
        </div>
      </div>
      <div className="panel">
        {!rows ? <p className="muted">Yuklanmoqda…</p> : rows.length ? (
          <div className="tablewrap">
            <Table className="resultstable">
              <thead><tr>{sort === 'rank' && <th>O‘rin</th>}<th>O‘quvchi</th><th>Imtihon</th><th>Ball</th><th>Foiz</th><th>Daraja</th><th>Rasch (75)</th><th>Vaqt</th><th>Sana</th><th></th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <React.Fragment key={r.id}>
                    <tr className={sort === 'rank' ? (r.rank <= 3 ? 'toprow' : !more && r.rank > lastRank - 3 && n > 6 ? 'lowrow' : '') : ''}>
                      {sort === 'rank' && <td><span className={'rankno' + (r.rank <= 3 ? ' r' + r.rank : '')}>{r.rank}</span></td>}
                      <td className="c-wide"><b>{r.student_name}</b><br /><small className="muted" translate="no">{r.username}{r.group_name && ' · ' + r.group_name}</small></td>
                      <td className="c-wide">{r.title}{r.mock_id ? <Badge color="indigo">mock</Badge> : null}
                        {r.variant_code && <><br /><small className="muted">Variant {r.variant_code}</small></>}
                        {r.my_block && <><br /><small>{r.my_block.name}: <b>{r.my_block.correct}/{r.my_block.total}</b> · {num(r.my_block.score)} ball</small></>}</td>
                      <td>{['cefr', 'subject'].includes(r.kind) ? <><b>{ml75(r.percent)}</b> / 75</> : <><b>{num(r.score)}</b> / {num(r.max_score)}</>}</td>
                      <td><div className="cellbar">{num(r.foiz)}%<Bar value={r.foiz} /></div></td>
                      <td><Badge color={levelTone(r.kind, r.level)}>{r.level}</Badge></td>
                      <td>{r.rasch_ball != null && !['cefr', 'ielts', 'daraja', 'sat'].includes(r.kind) ? <><b>{num(r.rasch_ball)}</b> <Badge color="teal">{r.rasch_grade}</Badge><br />
                        <small className="muted">{(r.rasch_method || '').startsWith('mock') ? 'kalibrlangan' : 'taxminiy'}</small></> : '—'}</td>
                      <td>{r.minutes ? r.minutes + ' daq.' : '—'}{r.leaves > 0 && <><br /><small className="leavechip" title="Imtihon oynasidan chiqishlar">⚠ {r.leaves} chiqish</small></>}</td>
                      <td>{fmtDate(r.submitted_at)}</td>
                      <td className="nowrap">
                        <button className="link" onClick={() => setOpen(open === r.id ? null : r.id)}>Bloklar</button>{' · '}
                        <button className="link" onClick={() => openAttempt(r.id)}>Tahlil</button>
                      </td>
                    </tr>
                    {open === r.id && (
                      <tr className="subrow"><td colSpan={sort === 'rank' ? 10 : 9}>
                        <div className="blockchips">
                          {r.breakdown.map((b) => <span key={b.name}>{b.name}: {b.total != null && <b>{b.correct}/{b.total}</b>} {b.ball != null ? `${num(b.ball)} / 75` : b.band != null ? `Band ${num(b.band)}` : `${num(b.score)} ball`}</span>)}
                        </div>
                      </td></tr>
                    )}
                  </React.Fragment>
                ))}
              </tbody>
            </Table>
            {more && <button className="ghost" onClick={loadMore}>Yana ko‘rsatish</button>}
          </div>
        ) : <Empty>Natija topilmadi.</Empty>}
      </div>
    </>
  );
}

const toLocal = (d) => {
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
};

const LANGS = ['Ingliz tili', 'Nemis tili', 'Xitoy tili', 'Turk tili', 'Arab tili', 'Koreys tili'];
const DTM_KINDS = [['full', 'To‘liq DTM (90 savol)'], ['majburiy', 'Faqat majburiy fanlar (30 savol)'], ['fan', 'Bitta fan (30 savol)'], ['ikki', 'Ikki fan (60 savol)']];

/* mock berilsa — tahrirlash: turi va fani o‘zgarmaydi */
function MockForm({ mock, onSaved, notify, pairs, dtmSubjects, subjects, darajas = [], sources, user }) {
  const base = new Date(); base.setDate(base.getDate() + 7); base.setHours(9, 0, 0, 0);
  const end = new Date(base); end.setHours(12);
  const res = new Date(base); res.setDate(res.getDate() + 2); res.setHours(18);
  const [f, setF] = useState(mock ? { ...mock, starts_at: mock.starts_at.slice(0, 16), ends_at: mock.ends_at.slice(0, 16), results_at: mock.results_at.slice(0, 16), source: mock.source || '' } : {
    title: '', kind: user.is_admin ? 'dtm' : 'subject', dtmSubject: user.subject || '', pair: 'Kimyo|Biologiya', subject: user.subject || 'Kimyo', module: 'academic',
    starts_at: toLocal(base), ends_at: toLocal(end), results_at: toLocal(res), price: user.is_admin ? null : 0, location: 'Onlayn', source: '', part: 'full',
  });
  const [sp] = useLoad(() => call('/public/overview').then((d) => d.section_prices));
  const priceOf = (kind, part) => sp?.[kind]?.[['ielts', 'cefr', 'daraja'].includes(kind) ? part : 'full'] ?? '';
  const price = f.price ?? priceOf(f.kind, f.part);   // null — hali tegilmagan: «Narxlar»dagi tavsiya
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const own = darajas.filter((l) => l.levels.length && (user.is_admin || l.value === user.subject));      // Goethe, HSK, TOPIK
  const dl = own.find((l) => l.value === f.lang) || own[0];
  const lv = dl?.levels.find((l) => l.value === f.level) || dl?.levels[0];
  // tur yoki bo‘lim o‘zgarsa — tavsiya etilgan narx qo‘yiladi (admin o‘zgartirishi mumkin)
  const setKindPart = (kind, part) => setF({ ...f, kind, part: kind === 'dtm' && !user.is_admin ? 'fan' : part, price: user.is_admin ? priceOf(kind, part) : 0 });
  // bitta fanlik DTMda o‘qituvchi tuzgan test ham tanlanadi: bazada shu fan savoli kam bo‘lsa ham
  const single = f.kind === 'dtm' && f.part === 'fan';
  const fans = Array.from(new Set([...dtmSubjects.map((x) => x.value), ...sources.filter((x) => x.balls).map((x) => x.subject)]));
  const dtmSubject = mock ? mock.subject : f.dtmSubject || fans[0] || '';
  const ownTest = single && sources.find((x) => x.source === f.source && x.subject === dtmSubject && x.balls);
  const save = async (e) => {
    e.preventDefault();
    const subject = f.kind === 'ielts' ? f.module : f.kind === 'cefr' ? LANGS[0] : f.kind === 'daraja' ? dl.value : single ? dtmSubject : f.subject;
    try {
      if (mock) await put(`/teacher/mocks/${mock.id}`, { ...f, price: Number(f.price) });
      else await post('/teacher/mocks', { ...f, subject, pair: f.kind === 'daraja' ? lv.value : f.pair, price: Number(price) });
      notify(mock ? 'O‘zgarishlar saqlandi.' : 'Mock yaratildi.'); onSaved();
    } catch (er) { notify(er.message, true); }
  };
  return (
    <form className="form panel" onSubmit={save}>
      <h3>{mock ? `Tahrirlash: ${mock.title}` : 'Yangi mock sessiyasi'}</h3>
      <div className="row3">
        <label>Nomi<input required minLength={3} value={f.title} onChange={set('title')} placeholder="DTM Mock №3 — Kimyo + Biologiya" /></label>
        {!mock && <><label>Turi<select value={f.kind} onChange={(e) => setKindPart(e.target.value, 'full')}>
          <option value="dtm">DTM test</option>
          {(user.is_admin || user.subject === 'Ingliz tili') && <><option value="ielts">IELTS (Listening, Reading, Writing)</option></>}
          {(user.is_admin || user.subject === LANGS[0]) && <option value="cefr">Multilevel (ingliz tili)</option>}
          {own.length > 0 && <option value="daraja">Til sertifikati: {own.map((l) => l.levels[0].name.replace(/ \S+$/, '')).join(', ')}</option>}
          {user.is_admin && <option value="sat">SAT (Reading and Writing, Math)</option>}
          <option value="subject">Fan sertifikati (rasmiy tuzilish, Rasch)</option>
        </select></label>
        {f.kind === 'ielts' && <label>Modul<select value={f.module} onChange={set('module')}><option value="academic">Academic</option><option value="general">General Training</option></select></label>}
        {f.kind === 'dtm' && <label>DTM turi<select value={f.part} onChange={(e) => setF({ ...f, part: e.target.value })}>
          {DTM_KINDS.filter(([v]) => user.is_admin || v === 'fan').map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select></label>}
        {f.kind === 'dtm' && ['full', 'ikki'].includes(f.part) && <label>Yo‘nalish / fan juftligi<PairSelect pairs={pairs} value={f.pair} onChange={(v) => setF({ ...f, pair: v })} /></label>}
        {single && <label>Fan{user.is_admin
          ? <select value={dtmSubject} onChange={(e) => setF({ ...f, dtmSubject: e.target.value, source: '' })}>{fans.map((x) => <option key={x}>{x}</option>)}</select>
          : <input disabled value={user.subject} />}</label>}
        {f.kind === 'subject' && <label>Fan{user.is_admin
          ? <select value={f.subject} onChange={set('subject')}>{subjects.map((x) => <option key={x.value} value={x.value}>{x.label}</option>)}</select>
          : <input disabled value={user.subject} />}</label>}
        {f.kind === 'daraja' && dl && <>
          <label>Til<select value={dl.value} onChange={set('lang')}>{own.map((l) => <option key={l.value}>{l.value}</option>)}</select></label>
          <label>Daraja<select value={lv.value} onChange={set('level')}>{dl.levels.map((l) => <option key={l.value} value={l.value}>{l.name}</option>)}</select></label>
        </>}</>}
      </div>
      {!mock && ['ielts', 'cefr', 'daraja'].includes(f.kind) && (
        <div className="partfield"><span>Bo‘lim — to‘liq test yoki faqat bittasi (narx avtomatik qo‘yiladi)</span>
          <PartPick value={f.part} onChange={(p) => setKindPart(f.kind, p)} prices={sp?.[f.kind]} skills={f.kind === 'daraja' ? ['listening', 'reading', 'writing'].map((x) => lv.modules.find((m) => m.value === x)?.name) : null} />
        </div>
      )}
      <div className="row3">
        <label>Boshlanish<input type="datetime-local" required value={f.starts_at} onChange={set('starts_at')} /></label>
        <label>Tugash (topshirish oxiri)<input type="datetime-local" required value={f.ends_at} onChange={set('ends_at')} /></label>
        <label>Natija e’lon qilinadi<input type="datetime-local" required value={f.results_at} onChange={set('results_at')} /></label>
      </div>
      <div className="row3">
        <label>Narxi (so‘m, 0 = bepul){!user.is_admin && ' — faqat admin'}<input type="number" required min={0} step={mock ? 1 : 1000} value={price} onChange={set('price')} disabled={!user.is_admin} /></label>
        <label>Joy<input value={f.location} onChange={set('location')} placeholder="Onlayn yoki manzil" /></label>
        <label>Savollar to‘plami (yuklangan fayl; fan sertifikatida 35 ta test bo‘ladi)<select value={f.source} onChange={set('source')}>
          <option value="">Butun baza (tasodifiy)</option>
          {sources.filter((x) => !single || x.subject === dtmSubject).map((x) => <option key={x.source + x.subject} value={x.source}>{x.source} — {x.subject} ({x.count} ta{x.balls ? `, ${num(x.balls)} ball` : ''})</option>)}
        </select></label>
      </div>
      <div className="formfoot"><small>Har bir o‘quvchiga savollar va variantlar tartibi alohida aralashtiriladi. {ownTest ? `Testda faqat shu to‘plamning ${ownTest.count} ta savoli bo‘ladi, jami ${num(ownTest.balls)} ball, vaqt 60 daqiqa.` : 'To‘plam yetmasa, savollar umumiy bazadan to‘ldiriladi.'}</small><button className="primary">Saqlash</button></div>
    </form>
  );
}

function Registrations({ mock, onClose, notify }) {
  const [rows, reload] = useLoad(() => call(`/teacher/mocks/${mock.id}/registrations`));
  const toggle = async (r) => {
    if (r.paid && !window.confirm(`${r.name}: to‘lov bekor qilinsinmi? Hamyondan to‘langan bo‘lsa, pul hamyonga qaytadi.`)) return;
    try { const x = await post(`/teacher/registrations/${r.id}/paid`, { paid: !r.paid }); notify(x.message); reload(); } catch (e) { notify(e.message, true); }
  };
  return (
    <div className="modalbg" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal widemodal">
        <Grip onClose={onClose} />
        <h2>Ro‘yxatdan o‘tganlar: {mock.title}</h2>
        <p className="muted">Narx: {fmtMoney(mock.price)}. To‘lovni qabul qilgach “Tasdiqlash”ni bosing — o‘quvchida “Boshlash” tugmasi ochiladi.</p>
        {rows?.length ? (
          <div className="tablewrap">
            <Table>
              <thead><tr><th>O‘quvchi</th><th>Telefon</th><th>Guruh</th><th>Yozilgan</th><th>Holat</th><th>To‘lov</th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id}>
                    <td><b>{r.name}</b><br /><small className="muted" translate="no">{r.username}</small></td>
                    <td>{r.phone || '—'}</td><td>{r.group_name || '—'}</td><td>{fmtDate(r.created_at)}</td>
                    <td>{r.attempt_status === 'submitted' ? <Badge color="green">Topshirgan</Badge> : r.attempt_status ? <Badge color="amber">Yechmoqda</Badge> : '—'}</td>
                    <td>{mock.price ? (
                      <button className={r.paid ? 'ghost sm paid' : 'primary sm'} onClick={() => toggle(r)}>{r.paid ? '✓ To‘langan' : 'Tasdiqlash'}</button>
                    ) : <Badge color="gray">Bepul</Badge>}</td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        ) : <Empty>Hali hech kim yozilmagan.</Empty>}
        <div className="modalbtns"><button className="ghost" onClick={onClose}>Yopish</button></div>
      </div>
    </div>
  );
}

export function TeacherMocks({ notify, openAttempt, user }) {
  const [mocks, reload] = useLoad(() => call('/mocks'));
  const [fmt] = useLoad(() => call('/formats'));
  const [qb] = useLoad(() => call('/teacher/questions?subject=__none__'));
  const [showForm, setShowForm] = useState(false);   // true — yangi mock, mock — tahrirlash
  const [regs, setRegs] = useState(null);
  const [rank, setRank] = useState(null);
  const remove = async (m) => {
    if (!window.confirm(`“${m.title}” o‘chirilsinmi?`)) return;
    try { const r = await del(`/teacher/mocks/${m.id}`); notify(r.message); reload(); } catch (e) { notify(e.message, true); }
  };
  return (
    <>
      <div className="panelhead">
        <p className="muted">Mock sessiyalarini rejalashtiring: topshirish oralig‘i, narx va natija e’lon qilinadigan sana. Mock tugagach Rasch avtomatik hisoblanadi; «Rasch» tugmasi bilan hoziroq oraliq natijani ko‘rasiz, «Asl holiga» — bekor qiladi.{!user.is_admin && ` Siz faqat «${user.subject}» fan mocklarini boshqarasiz.`}</p>
        <button className="primary" onClick={() => setShowForm(!showForm)}><Plus size={15} /> {showForm ? 'Yopish' : 'Yangi mock'}</button>
      </div>
      {showForm && fmt && <MockForm key={showForm.id || 'yangi'} mock={showForm.id ? showForm : null} pairs={fmt.dtm.pairs} dtmSubjects={fmt.dtm.single_subjects || []} subjects={fmt.subject.subjects} darajas={fmt.daraja?.langs} sources={qb?.sources || []} user={user} notify={notify} onSaved={() => { setShowForm(false); reload(); }} />}
      <div className="panel">
        {mocks?.length ? (
          <div className="tablewrap">
            <Table>
              <thead><tr><th>Mock</th><th>Topshirish vaqti</th><th>Natija e’loni</th><th>Narx</th><th>Ishtirokchilar</th><th>Holat</th><th></th></tr></thead>
              <tbody>
                {mocks.map((m) => (
                  <tr key={m.id}>
                    <td><b>{m.title}</b><br /><Badge color={KIND[m.kind].color}>{KIND[m.kind].label}</Badge>{m.part_label && m.part !== 'full' && <> <Badge color="amber">{m.part_label}</Badge></>} <small className="muted">{m.duration} daq. · {m.location}</small></td>
                    <td>{fmtDate(m.starts_at)}<br /><small className="muted">→&nbsp;{fmtDate(m.ends_at)}</small></td>
                    <td><b>{fmtDate(m.results_at)}</b></td>
                    <td>{fmtMoney(m.price)}</td>
                    <td>{m.registrations}&nbsp;yozilgan · {m.submitted}&nbsp;topshirgan{m.in_progress ? <> · <b>{m.in_progress} yechmoqda</b></> : null}
                      {m.source && <><br /><small className="muted">To‘plam: {m.source}</small></>}
                      {m.rasch_at && <><br /><Badge color="teal">Rasch: {fmtDate(m.rasch_at)}</Badge></>}{m.unpaid ? <><br /><Badge color="amber">{m.unpaid} ta to‘lov kutilmoqda</Badge></> : null}</td>
                    <td><Badge color={STATE[m.state][1]}>{STATE[m.state][0]}</Badge></td>
                    <td className="nowrap">
                      {user.is_admin && <><button className="link" onClick={() => setRegs(m)}>Ro‘yxat</button>{' · '}</>}
                      <button className="link" onClick={() => setRank(m.id)}>Reyting</button>{' · '}
                      {m.can_manage && <><RaschButtons mock={m} notify={notify} reload={reload} />{' '}
                        <button className="iconbtn" title="Tahrirlash" onClick={() => { setShowForm(m); window.scrollTo(0, 0); }}><Pencil size={15} /></button>
                        <button className="iconbtn" title="O‘chirish" onClick={() => remove(m)}><Trash2 size={15} /></button></>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        ) : <Empty>Mock yo‘q. “Yangi mock” tugmasi bilan yarating.</Empty>}
      </div>
      {regs && <Registrations mock={regs} notify={notify} onClose={() => { setRegs(null); reload(); }} />}
      {rank && <RankingModal mockId={rank} onClose={() => setRank(null)} openAttempt={openAttempt} />}
    </>
  );
}

export function TeacherWritings({ notify }) {
  const [list, reload] = useLoad(() => call('/writings'));
  const [draft, setDraft] = useState({});
  const [tab, setTab] = useState('pending');
  const save = async (id, fromAuto = false) => {
    const d = draft[id] || {};
    try {
      const w = list.find((x) => x.id === id);
      const body = fromAuto ? { from_auto: true, feedback: d.feedback || '' }
        : w.kind === 'ielts' ? { band: Number(d.score), feedback: d.feedback || '' } : { score: Number(d.score), feedback: d.feedback || '' };
      const r = await post(`/writings/${id}/grade`, body);
      notify(fromAuto ? `Taxmin tasdiqlandi: ${r.band != null ? 'Band ' + r.band : r.score + '/100'}` : 'Bahoingiz saqlandi.');
      reload();
    } catch (e) { notify(e.message, true); }
  };
  const shown = (list || []).filter((w) => (tab === 'pending' ? w.status === 'pending' : w.status === 'checked'));
  return (
    <div className="panel">
      <div className="panelhead">
        <h3>Yozma ishlar</h3>
        <div className="seg">
          <button className={tab === 'pending' ? 'on' : ''} onClick={() => setTab('pending')}>Tekshirilmagan ({(list || []).filter((w) => w.status === 'pending').length})</button>
          <button className={tab === 'checked' ? 'on' : ''} onClick={() => setTab('checked')}>Tekshirilgan</button>
        </div>
      </div>
      {shown.length ? shown.map((w) => {
        const d = draft[w.id] || {};
        return (
          <div className="teacherwork" key={w.id}>
            <div className="workhead">
              <div>
                <b>{w.title}</b>
                <p>{w.student_name}{w.mine && <> <Badge color="green">sizning o‘quvchingiz</Badge></>}{w.group_name && ' · ' + w.group_name} · {w.subject} · {fmtDate(w.created_at)}</p>
              </div>
              <div>{w.kind === 'cefr' && <Badge color="teal">Multilevel {w.task === 't11' ? 'Task 1.1' : w.task === 't12' ? 'Task 1.2' : w.task === 't2' ? 'Task 2' : 'Writing'}</Badge>}{w.kind === 'ielts' && <Badge color="indigo">IELTS {w.task === 't1' ? 'Task 1' : 'Task 2'}</Badge>} <Badge color={w.status === 'checked' ? 'green' : 'amber'}>{w.status === 'checked' ? 'Tekshirilgan' : 'Tekshirilmagan'}</Badge></div>
            </div>
            {w.body && <div className="workbody" translate="no">{w.body}</div>}
            <WritingFiles files={w.file_urls || w.files} />
            <AutoEstimate auto={w.auto} kind={w.kind} />
            {w.status !== 'checked' ? (
              <>
              <div className="gradechoice">
                <b>Bahoni qanday qo‘yasiz?</b>
                {w.auto ? (
                  <button className="primary sm" onClick={() => save(w.id, true)}>
                    <Check size={14} /> Taxminni tasdiqlash — {w.kind === 'ielts' ? 'Band ' + String(w.auto.band).replace('.', ',') : w.auto.score + '/100'}
                  </button>
                ) : <span className="muted">Avtomatik taxmin yo‘q (faqat rasm yuborilgan) — bahoni o‘zingiz qo‘ying.</span>}
                <span className="muted">yoki pastda o‘z bahoingizni yozing</span>
              </div>
              <div className="grading">
                <label>{w.kind === 'ielts' ? 'Band (0–9)' : 'Ball (0–100)'}
                  <input type="number" min={0} max={w.kind === 'ielts' ? 9 : 100} step={w.kind === 'ielts' ? 0.5 : 1} value={d.score ?? ''} onChange={(e) => setDraft({ ...draft, [w.id]: { ...d, score: e.target.value } })} />
                  {w.auto && <button type="button" className="ghost sm" onClick={() => setDraft({ ...draft, [w.id]: { ...d, score: w.kind === 'ielts' ? w.auto.band : w.auto.score, feedback: d.feedback || w.auto.tips.join(' ') } })}>Taxmindan boshlab o‘zgartirish</button>}
                </label>
                <label>Izoh<textarea rows={2} value={d.feedback || ''} onChange={(e) => setDraft({ ...draft, [w.id]: { ...d, feedback: e.target.value } })} placeholder="Kuchli tomonlari va tuzatish kerak bo‘lgan jihatlar…" /></label>
                <button className="primary" disabled={d.score === undefined || d.score === ''} onClick={() => save(w.id)}>O‘z bahoimni saqlash</button>
              </div>
              </>
            ) : <div className="graded">Bahosi: <b>{w.band != null ? `Band ${w.band}` : `${w.score}/100`}</b>
                {' '}<Badge color={w.graded_from === 'auto' ? 'teal' : 'indigo'}>{w.graded_from === 'auto' ? 'taxmin tasdiqlangan' : 'o‘qituvchi bahosi'}</Badge>
                {w.checked_by_name && <small className="muted"> · {w.checked_by_name}</small>}{w.feedback && ' · ' + w.feedback}</div>}
          </div>
        );
      }) : <Empty>{tab === 'pending' ? 'Tekshiriladigan ish yo‘q.' : 'Tekshirilgan ish yo‘q.'}</Empty>}
    </div>
  );
}

const POOLS = [['all', 'Hammasi'], ['dtm', 'DTM (davlat imtihoni)'], ['cert', 'Milliy sertifikat'], ['sat', 'SAT'], ['olimp', 'Olimpiada'], ['mashq', 'Mashq'], ['maktab', 'Maktabga tayyorlov'], ['dastur', 'Dasturlash tillari'], ['general', 'Umumiy'], ['prava', 'Prava'], ['archive', 'Arxiv']];
const POOL_NAME = { '': 'Umumiy', dtm: 'DTM', cert: 'Sertifikat', sat: 'SAT', olimp: 'Olimpiada', mashq: 'Mashq', maktab: 'Maktabga tayyorlov', prava: 'Prava', dastur: 'Dasturlash tillari', archive: 'Arxiv' };
const POOL_TONE = { '': 'gray', dtm: 'indigo', cert: 'teal', sat: 'orange', olimp: 'orange', mashq: 'green', maktab: 'teal', dastur: 'indigo', prava: 'orange', archive: 'amber' };

export function QuestionBank({ notify, user }) {
  const [subject, setSubject] = useState(user.subject || 'Kimyo');
  const [imp, setImp] = useState(false);
  const [texts, setTexts] = useState(false);
  const canTexts = user.is_admin || user.subject === 'Ingliz tili';
  const [pool, setPool] = useState('all');
  const [owner, setOwner] = useState(user.is_dev ? 'base' : 'teacher');      // o‘qituvchilar kiritgani va platforma bazasi alohida
  const [d, reload] = useLoad(() => call('/teacher/questions?owner=' + owner + '&subject=' + encodeURIComponent(subject) + (pool !== 'all' ? '&pool=' + pool : '')), [subject, pool, owner]);
  const empty = { subject, topic: '', level: '', prompt: '', options: ['', '', '', ''], answer: 'A', difficulty: 0, source: '', ball: '', pool: ['cert', 'dtm', 'sat', 'olimp', 'mashq', 'maktab', 'dastur'].includes(pool) ? pool : '' };
  const pc = d?.pools?.[subject] || {};
  const setQPool = async (q, value) => {
    try { const r = await put(`/teacher/questions/${q.id}/pool`, { pool: value }); notify(r.message); reload(); } catch (e) { notify(e.message, true); }
  };
  const setBall = async (q, value) => {
    if ((value ? Number(value) : null) === (q.ball ?? null)) return;
    try { const r = await put(`/teacher/questions/${q.id}/ball`, { ball: value ? Number(value) : null }); notify(r.message); } catch (e) { notify(e.message, true); }
    reload();
  };
  const [f, setF] = useState(null);
  const inSet = f && (d?.sources || []).find((x) => x.source === f.source.trim() && x.subject === f.subject);
  const subjects = user.is_admin
    ? Array.from(new Set(['Ona tili', 'Matematika', 'Tarix', 'Kimyo', 'Biologiya', 'Fizika', 'Ingliz tili', ...(d?.subject_list || []), ...Object.keys(d?.subjects || {})]))
    : [user.subject];
  const removeSource = async (src) => {
    if (!window.confirm(`«${src}» to‘plamidagi barcha savollar o‘chirilsinmi?`)) return;
    try { const r = await post('/teacher/questions/delete_source', { source: src }); notify(r.message); reload(); } catch (e) { notify(e.message, true); }
  };

  const save = async (e) => {
    e.preventDefault();
    try {
      const body = { ...f, difficulty: Number(f.difficulty), ball: f.source.trim() && f.ball ? Number(f.ball) : null };
      if (f.id) { notify((await put('/teacher/questions/' + f.id, body)).message); setF(null); reload(); return; }
      await post('/teacher/questions', body); notify('Savol qo‘shildi.'); if (!user.is_dev) setOwner('teacher'); setF({ ...empty, subject: f.subject, topic: f.topic, source: f.source, ball: f.ball, pool: f.pool }); reload(); } catch (er) { notify(er.message, true); }
  };
  const edit = (q) => {
    setF({ id: q.id, subject: q.subject, topic: q.topic || '', level: q.level || '', prompt: q.prompt, options: q.options, answer: q.answer, difficulty: q.difficulty, source: q.source || '', ball: q.ball ?? '', pool: q.pool || '' });
    setImp(false); window.scrollTo(0, 0);
  };
  const remove = async (id) => {
    if (!window.confirm('Savol o‘chirilsinmi?')) return;
    try { const r = await del('/teacher/questions/' + id); notify(r.message); reload(); } catch (e) { notify(e.message, true); }
  };

  return (
    <>
      <div className="filters">
        <div className="seg wrap">
          {subjects.map((s) => <button key={s} className={s === subject ? 'on' : ''} onClick={() => setSubject(s)}>{s === 'Tarix' ? 'O‘zb. tarixi' : s} <small>{d?.subjects?.[s] || 0}</small></button>)}
        </div>
        <div className="quick">
          <button className="primary" onClick={() => { setImp(!imp); setF(null); }}>{imp ? 'Yopish' : 'Test yuklash (Word, PDF, matn, surat)'}</button>
          <button className="ghost" onClick={() => { setF(f ? null : { ...empty }); setImp(false); }}><Plus size={15} /> {f ? 'Yopish' : 'Savolni qo‘lda yozish'}</button>
          {canTexts && <button className={texts ? 'primary' : 'ghost'} onClick={() => setTexts(!texts)}>Reading / Listening</button>}
        </div>
      </div>
      <div className="filters">
        <div className="seg" role="group" aria-label="Savollar kimniki">
          {[['teacher', 'O‘qituvchi kiritgan savollar'], ['base', 'DTM PRO bazasi']].map(([k, l]) => (
            <button key={k} className={owner === k ? 'on' : ''} aria-pressed={owner === k} onClick={() => setOwner(k)}>{l} <small>{d?.owners?.[k] || 0}</small></button>
          ))}
        </div>
        <div className="seg wrap">
          {POOLS.filter(([k]) => !['sat', 'olimp', 'mashq', 'maktab', 'dastur', 'prava'].includes(k) || pc[k]).map(([k, l]) => (
            <button key={k} className={pool === k ? 'on' : ''} onClick={() => setPool(k)}>{l} <small>{k === 'all' ? (pc.dtm || 0) + (pc.cert || 0) + (pc.sat || 0) + (pc.olimp || 0) + (pc.mashq || 0) + (pc.maktab || 0) + (pc.dastur || 0) + (pc.general || 0) : pc[k] || 0}</small></button>
          ))}
        </div>
      </div>
      {texts && <PassagesAdmin notify={notify} />}
      {imp && <ImportPanel user={user} subjects={subjects} notify={notify} onDone={(subj) => { setImp(false); setSubject(subj); if (!user.is_dev) setOwner('teacher'); reload(); }} />}
      {d?.sources?.length > 0 && (
        <div className="blockchips">
          {d.sources.filter((x) => x.subject === subject).map((x) => (
            <span key={x.source}>To‘plam «{x.source}»: <b>{x.count}</b> ta{x.balls ? <>, jami <b>{num(x.balls)}</b> ball</> : null} {!x.source.startsWith('DTM PRO:') && <button className="iconbtn" title="To‘plamni o‘chirish" onClick={() => removeSource(x.source)}><Trash2 size={13} /></button>}</span>
          ))}
        </div>
      )}
      <p className="muted small">DTM mockiga «DTM» va «Umumiy» savollar, Milliy sertifikat uslubidagi fan mockiga «Sertifikat» va «Umumiy» savollar tushadi. «Arxiv»dagi savollar imtihonga tushmaydi. To‘liq DTM uchun fanda kamida 30 ta, fan yo‘nalishda ham, majburiy blokda ham bo‘lsa 40 ta savol kerak.</p>
      {d?.programs?.length > 0 && (
        <details className="panel programs">
          <summary>Savollar manbasi va imtihon dasturi</summary>
          <p className="muted small">Platforma savollarini DTM PRO tuzgan. Ular rasmiy variantlardan ko‘chirilmagan, lekin imtihonda har bo‘limdan rasmiy dasturdagi ulushda tushadi.</p>
          <div className="twocol">
            {d.programs.map((p) => (
              <div key={p.title}>
                <b>{p.title}</b>
                {p.sections.map((s) => <div className="kindrow" key={s.name}><span>{s.name}</span><Bar value={s.percent} tone="good" /><b>{s.percent}%</b></div>)}
                <small className="muted">Manba: <a href={p.source.url} target="_blank" rel="noopener noreferrer">{p.source.title}</a>. {p.source.note}</small>
              </div>
            ))}
          </div>
          <p className="muted small">Savollar soni va ballar: <a href={d.format_source.url} target="_blank" rel="noopener noreferrer">{d.format_source.title}</a>. {d.format_source.note}</p>
        </details>
      )}
      {f && (
        <form className="form panel" onSubmit={save}>
          {f.id && <h3>Savolni tahrirlash</h3>}
          <div className="row3">
            <label>Fan<select value={f.subject} onChange={(e) => setF({ ...f, subject: e.target.value })}>{subjects.map((s) => <option key={s}>{s}</option>)}</select></label>
            <label>Mavzu<input value={f.topic} onChange={(e) => setF({ ...f, topic: e.target.value })} placeholder="Masalan: Organik kimyo" /></label>
            <label>Qiyinlik (−3 oson … +3 qiyin)<input type="number" step="0.1" min={-4} max={4} value={f.difficulty} onChange={(e) => setF({ ...f, difficulty: e.target.value })} /></label>
          </div>
          <div className="row2">
            <label>Test (to‘plam) nomi, ixtiyoriy<input maxLength={120} list="tests" value={f.source} onChange={(e) => setF({ ...f, source: e.target.value })} placeholder="Masalan: Kimyo, 1-chorak DTM" /></label>
            <datalist id="tests">{(d?.sources || []).filter((x) => x.subject === f.subject && !x.source.startsWith('DTM PRO:')).map((x) => <option key={x.source} value={x.source} />)}</datalist>
            <label>Shu savol uchun ball<input type="number" step="0.1" min={0.1} max={100} disabled={!f.source.trim()} value={f.ball} onChange={(e) => setF({ ...f, ball: e.target.value })} placeholder={f.source.trim() ? '3,1 (DTM bali)' : 'Avval test nomini yozing'} /></label>
          </div>
          <p className="muted small">{inSet ? `«${inSet.source}» testida hozir ${inSet.count} ta savol${inSet.balls ? `, jami ${num(inSet.balls)} ball` : ''}. ` : ''}Tayyor testni o‘quvchilarga ochish: {user.is_admin ? '«Mock va to‘lovlar»' : '«Fan mocklari»'} sahifasida «Yangi mock», turi «DTM test», «Bitta fan» va shu to‘plam. To‘liq DTM va mashqda rasmiy ballar qoladi.</p>
          <label className="inline">Qaysi imtihon uchun<select value={f.pool} onChange={(e) => setF({ ...f, pool: e.target.value })}>
            <option value="">Umumiy (DTM va sertifikat)</option><option value="dtm">Faqat DTM</option><option value="cert">Faqat Milliy sertifikat</option>{['Ingliz tili', 'Matematika'].includes(f.subject) && <option value="sat">Faqat SAT</option>}{(pc.olimp || pc.mashq) && <option value={pc.olimp ? 'olimp' : 'mashq'}>Faqat olimpiada{pc.mashq ? ' va quiz' : ''}</option>}{pc.maktab && <option value="maktab">Faqat maktabga tayyorlov</option>}{pc.dastur && <option value="dastur">Faqat dasturlash tillari (mavzuga til nomi yoziladi)</option>}
          </select></label>
          <label>Savol matni (formula: x^{2}, H_{2}O, √(9), a/b)<textarea required rows={3} value={f.prompt} onChange={(e) => setF({ ...f, prompt: e.target.value })} /></label>
          <div className="formfoot">
            <label className="ghost sm">Rasm qo‘shish<input type="file" accept="image/png,image/jpeg,image/gif,image/webp" hidden onChange={async (e) => {
              const file = e.target.files[0]; if (!file) return;
              try { const mark = await uploadPhoto(file); setF((x) => ({ ...x, prompt: x.prompt + '\n' + mark })); } catch (er) { notify(er.message, true); }
              e.target.value = '';
            }} /></label>
            {f.prompt && <div className="preview"><small className="muted">Ko‘rinishi:</small> <RichText text={f.prompt} /></div>}
          </div>
          <div className="optedit">
            {f.options.map((o, i) => {
              const L = String.fromCharCode(65 + i);
              return (
                <label key={L} className={f.answer === L ? 'right' : ''}>
                  <span><input type="radio" name="ans" checked={f.answer === L} onChange={() => setF({ ...f, answer: L })} /> {L} variant {f.answer === L && '(to‘g‘ri)'}</span>
                  <input required value={o} onChange={(e) => { const opts = [...f.options]; opts[i] = e.target.value; setF({ ...f, options: opts }); }} />
                </label>
              );
            })}
          </div>
          <div className="formfoot"><small>To‘g‘ri javobni radio tugma bilan belgilang.</small><button className="primary">Saqlash</button></div>
        </form>
      )}
      <div className="panel">
        {d?.questions?.length ? d.questions.map((q) => ({ ...q, say: speller(q.subject, q) })).map((q, i) => (
          <div className="qrow" key={q.id}>
            <span className="qn">{i + 1}</span>
            <div>
              <RichText as="p" text={q.say(q.prompt)} />
              <div className="rqopts">{q.qtype === 'text' && <span className="right"><b>Javob</b> <RichText text={q.say(q.answer)} /></span>}{q.options.map((o, j) => { const L = String.fromCharCode(65 + j); return <span key={L} className={L === q.answer ? 'right' : ''}><b>{L}</b> <RichText text={q.say(o)} /></span>; })}</div>
              <small className="muted"><Badge color={POOL_TONE[q.pool || ''] || 'gray'}>{POOL_NAME[q.pool || '']}</Badge> {q.topic}{q.level && ' · ' + q.level}{q.center_id && q.source ? ' · to‘plam: ' + q.source : ''} · <span className="nowrap">qiyinlik {q.difficulty}</span>{q.base_difficulty != null && ` (Rasch kalibrlangan; asli ${q.base_difficulty})`}</small>
              <small className="origin">{q.center_id ? <Badge color="green">{q.origin}</Badge> : q.origin}</small>
            </div>
            <div className="qactions">
              {(user.is_dev || (q.center_id && q.center_id === user.center_id)) ? <>
                {q.source && !q.source.startsWith('DTM PRO:') && <input className="smallinput" type="number" step="0.1" min={0.1} max={100} key={q.ball ?? ''} defaultValue={q.ball ?? ''} placeholder="Ball" aria-label="Savol bali" title="Savol bali (bitta fanlik DTM testida)" onBlur={(e) => setBall(q, e.target.value)} />}
                <select className="poolselect" value={q.pool || ''} title="Qaysi imtihonga tushadi" onChange={(e) => setQPool(q, e.target.value)}>
                  <option value="">Umumiy</option><option value="dtm">DTM</option><option value="cert">Sertifikat</option>{(q.pool === 'sat' || ['Ingliz tili', 'Matematika'].includes(q.subject)) && <option value="sat">SAT</option>}{(q.pool === 'olimp' || pc.olimp) && <option value="olimp">Olimpiada</option>}{(q.pool === 'mashq' || pc.mashq) && <option value="mashq">Mashq</option>}{(q.pool === 'maktab' || pc.maktab) && <option value="maktab">Maktabga tayyorlov</option>}{(q.pool === 'dastur' || pc.dastur) && <option value="dastur">Dasturlash tillari</option>}<option value="archive">Arxiv</option>
                </select>
              {q.pool !== 'archive' && !q.source?.startsWith('DTM PRO:') && <button className="iconbtn" title="Tahrirlash" onClick={() => edit(q)}><Pencil size={15} /></button>}
              <button className="iconbtn" title="O‘chirish" onClick={() => remove(q.id)}><Trash2 size={15} /></button>
              </> : <Badge color="gray">Platforma</Badge>}
            </div>
          </div>
        )) : <Empty>{owner === 'teacher' && !d?.owners?.teacher ? 'Bu fandan o‘qituvchilar hali savol kiritmagan. Yuqoridan fayl yuklang yoki savolni qo‘lda yozing.' : 'Bu bo‘limda savol yo‘q.'}</Empty>}
      </div>
    </>
  );
}

function SectionPricesEditor({ notify }) {
  const [sp, reload] = useLoad(() => call('/public/overview').then((d) => d.section_prices));
  const [v, setV] = useState(null);
  const cur = v || sp;
  if (!cur) return null;
  const rows = [['sat', 'SAT', ['', 'verbal', 'math', 'full']], ['ielts', 'IELTS', ['listening', 'reading', 'writing', 'full']], ['cefr', 'Multilevel', ['listening', 'reading', 'writing', 'full']], ['daraja', 'Goethe / HSK / TOPIK', ['listening', 'reading', 'writing', 'full']],
    ['dtm', 'DTM mock', ['', '', '', 'full']], ['subject', 'Fan mock', ['', '', '', 'full']]];
  const setP = (k, p, val) => setV({ ...cur, [k]: { ...cur[k], [p]: val } });
  const save = async () => {
    const prices = Object.fromEntries(Object.entries(cur).map(([k, o]) => [k, Object.fromEntries(Object.entries(o).map(([p, x]) => [p, Number(x) || 0]))]));
    try { const r = await put('/teacher/section_prices', { prices }); notify(r.message); setV(null); reload(); } catch (e) { notify(e.message, true); }
  };
  return (
    <div className="panel">
      <h3>Mock narxlari — bo‘limlar bo‘yicha</h3>
      <p className="muted">Yangi mock yaratilganda shu narx avtomatik qo‘yiladi va «Narxlar» sahifasida ko‘rinadi. To‘liq test bo‘limlar yig‘indisidan arzon bo‘lsa, o‘quvchiga tejash ko‘rsatiladi.</p>
      <div className="tablewrap"><Table className="compact">
        <thead><tr><th>Imtihon</th><th>Listening</th><th>Reading</th><th>Writing</th><th>To‘liq / bitta mock</th></tr></thead>
        <tbody>{rows.map(([k, l, parts]) => (
          <tr key={k}><td><b>{l}</b></td>
            {parts.map((p, i) => <td key={i}>{p
              ? <><input className="smallinput" type="number" min={0} step={1000} value={cur[k][p]} onChange={(e) => setP(k, p, e.target.value)} />{p === 'math' && <small className="muted"> Math</small>}</> : '—'}</td>)}
          </tr>))}</tbody>
      </Table></div>
      <div className="formfoot"><small>So‘mda. Mavjud mocklar narxi o‘zgarmaydi — ularni «Mock va to‘lovlar»da tahrirlang.</small><button className="primary" disabled={!v} onClick={save}>Saqlash</button></div>
    </div>
  );
}

export function PlansEditor({ notify }) {
  const [plans, reload] = useLoad(() => call('/public/overview').then((d) => d.plans));
  const [edit, setEdit] = useState({});
  const save = async (p) => {
    const e = edit[p.id];
    try {
      await put('/teacher/plans/' + p.id, { name: e.name, price: Number(e.price), period: e.period, features: e.features.split('\n'), highlight: e.highlight });
      notify('Tarif saqlandi.');
      setEdit({ ...edit, [p.id]: undefined });
      reload();
    } catch (er) { notify(er.message, true); }
  };
  return (
    <>
      <SectionPricesEditor notify={notify} />
      <p className="muted">Tariflar bosh sahifadagi “Narxlar” bo‘limida ko‘rinadi. Har bir mock narxi “Mock imtihonlar” bo‘limida alohida belgilanadi.</p>
      <div className="plans">
        {(plans || []).map((p) => {
          const e = edit[p.id];
          return (
            <div className={'plan ' + (p.highlight ? 'hot' : '')} key={p.id}>
              {e ? (
                <div className="form">
                  <label>Nomi<input value={e.name} onChange={(x) => setEdit({ ...edit, [p.id]: { ...e, name: x.target.value } })} /></label>
                  <label>Narx (so‘m)<input type="number" min={0} step={1000} value={e.price} onChange={(x) => setEdit({ ...edit, [p.id]: { ...e, price: x.target.value } })} /></label>
                  <label>Davr<input value={e.period} onChange={(x) => setEdit({ ...edit, [p.id]: { ...e, period: x.target.value } })} /></label>
                  <label>Imkoniyatlar (har qatorda bittadan)<textarea rows={5} value={e.features} onChange={(x) => setEdit({ ...edit, [p.id]: { ...e, features: x.target.value } })} /></label>
                  <label className="check"><input type="checkbox" checked={e.highlight} onChange={(x) => setEdit({ ...edit, [p.id]: { ...e, highlight: x.target.checked } })} /> “Eng ommabop” belgisi</label>
                  <button className="primary" onClick={() => save(p)}>Saqlash</button>
                </div>
              ) : (
                <>
                  <h3>{p.name}</h3>
                  <div className="price">{Number(p.price).toLocaleString('ru-RU')}<small> so‘m {p.period && '/ ' + p.period}</small></div>
                  <ul>{p.features.map((x) => <li key={x}>{x}</li>)}</ul>
                  <button className={p.highlight ? 'lightbtn wide' : 'ghost wide'} onClick={() => setEdit({ ...edit, [p.id]: { ...p, features: p.features.join('\n'), highlight: !!p.highlight } })}>Tahrirlash</button>
                </>
              )}
            </div>
          );
        })}
      </div>
    </>
  );
}

function GroupCell({ student, notify, onDone }) {
  const [v, setV] = useState(student.group_name || '');
  const save = async () => {
    if (v.trim() === (student.group_name || '')) return;
    try { const r = await put(`/teacher/students/${student.id}/group`, { group_name: v }); setV(r.group_name); notify?.(`${student.name}: guruh saqlandi.`); onDone(); } catch (e) { notify?.(e.message, true); }
  };
  return <input className="groupinput" list="guruhlar" value={v} maxLength={40} placeholder="Guruh yozing" aria-label={`${student.name} guruhi`}
    onChange={(e) => setV(e.target.value)} onBlur={save} onKeyDown={(e) => { if (e.key === 'Enter') e.target.blur(); }} />;
}

export function StudentsList({ user, notify }) {
  const [rows, reload] = useLoad(() => call('/teacher/students'));
  const [group, setGroup] = useState('');
  const [byName, setByName] = useState(false);
  const [ch] = useLoad(() => (user?.is_dev ? call('/choices') : Promise.resolve(null)));
  const exp = (fmt) => download(`/teacher/students/export?fmt=${fmt}` + (group ? '&group=' + encodeURIComponent(group) : ''), `reyting.${fmt}`).catch((e) => notify?.(e.message, true));
  const move = async (r, id) => {
    try { const x = await put(`/admin/students/${r.id}/center`, { center_id: id === 'solo' ? null : Number(id) }); notify?.(x.message); reload(); } catch (e) { notify?.(e.message, true); }
  };
  const remove = async (r) => {
    if (!window.confirm(`${r.name} (${r.username}) butunlay o‘chirilsinmi? Natijalari va yozma ishlari ham o‘chadi.`)) return;
    try { const x = await del(`/teacher/students/${r.id}`); notify?.(x.message); reload(); } catch (e) { notify?.(e.message, true); }
  };
  if (!rows) return <p className="muted">Yuklanmoqda…</p>;
  const place = (r) => (group ? r.group_place : r.place);
  const list = rows.filter((r) => !group || r.group === group);
  if (!byName) list.sort((a, b) => (place(a) ?? Infinity) - (place(b) ?? Infinity) || 0);
  const groups = [...new Set(rows.map((r) => r.group))].sort();
  return (
    <>
    <div className="filters">
      <select value={group} onChange={(e) => setGroup(e.target.value)} aria-label="Guruh">
        <option value="">Barcha guruhlar</option>{groups.map((g) => <option key={g}>{g}</option>)}
      </select>
      <div className="seg">
        <button className={byName ? '' : 'on'} aria-pressed={!byName} onClick={() => setByName(false)}>Reyting</button>
        <button className={byName ? 'on' : ''} aria-pressed={byName} onClick={() => setByName(true)}>Ism bo‘yicha</button>
      </div>
      <div className="exportbtns">
        <span className="muted small"><Download size={14} /> Reytingni yuklab olish:</span>
        {[['pdf', 'PDF'], ['xlsx', 'Excel'], ['docx', 'Word']].map(([k, l]) => <button key={k} className="ghost sm" onClick={() => exp(k)}>{l}</button>)}
      </div>
    </div>
    <div className="panel">
      <datalist id="guruhlar">{[...new Set(rows.map((r) => r.group_name).filter(Boolean))].map((g) => <option key={g} value={g} />)}</datalist>
      {rows.length ? (
        <div className="tablewrap">
          <Table>
            <thead><tr><th>O‘rin</th><th>O‘quvchi</th><th>Fan · o‘qituvchi</th><th>Markaz</th><th>Telefon</th><th>Guruh</th><th>Imtihonlar</th><th>O‘rtacha</th><th>Oxirgi faollik</th>{user?.is_admin && <><th>Hamyon</th><th></th></>}</tr></thead>
            <tbody>
              {list.map((r) => (
                <tr key={r.id}>
                  <td>{place(r) ? <span className={'rankno' + (place(r) <= 3 ? ' r' + place(r) : '')}>{place(r)}</span> : '—'}</td>
                  <td><b>{r.name}</b>{r.mine && <> <Badge color="green">sizni tanlagan</Badge></>}<br /><small className="muted" translate="no">{r.username}</small></td>
                  <td>{r.study_subject ? [r.study_subject, r.study_subject2].filter(Boolean).join(', ') : <span className="muted">tanlanmagan</span>}{r.lang_goal && [r.study_subject, r.study_subject2].some((s) => s === 'Rus tili' || isLang(s || '')) && <><br /><small>Maqsadi: {PURPOSES.find(([v]) => v === r.lang_goal)?.[1]}{r.lang_level && `, ${langLevel([r.study_subject, r.study_subject2].find((s) => isLang(s || '')), r.lang_level)}`}</small></>}{(r.teacher_name || r.teacher2_name) && <><br /><small className="muted">{[r.teacher_name, r.teacher2_name].filter(Boolean).join(', ')}</small></>}</td>
                  <td>{ch ? <select className="smallselect" aria-label="Markaz" value={ch.centers.find((c) => c.name === r.center_name)?.id || (r.solo ? 'solo' : '')} onChange={(e) => move(r, e.target.value)}><option value="" disabled>tanlamagan</option><option value="solo">Mustaqil</option>{ch.centers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select> : r.center_name || '—'}</td>
                  <td>{r.phone || '—'}</td><td>{user?.is_admin || r.mine ? <GroupCell student={r} notify={notify} onDone={reload} /> : r.group_name || '—'}</td><td>{r.attempts}</td>
                  <td>{r.avg != null ? <div className="cellbar">{r.avg}%<Bar value={r.avg} /></div> : '—'}</td>
                  <td>{r.last ? fmtDate(r.last) : <span className="muted"><Activity size={13} /> hali yo‘q</span>}</td>
                  {user?.is_admin && <><td><BalanceButton student={r} notify={notify} onDone={reload} /></td><td><button className="iconbtn" title="O‘quvchini o‘chirish" onClick={() => remove(r)}><Trash2 size={15} /></button></td></>}
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
      ) : <Empty>O‘quvchi yo‘q.</Empty>}
    </div>
    </>
  );
}
